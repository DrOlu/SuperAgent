import { createHash } from 'node:crypto'
import { cpSync, mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { resolveMigrationsPath } from '@test-helpers/db/internal/migrationsPath'
import Database from 'better-sqlite3'
import { drizzle } from 'drizzle-orm/better-sqlite3'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { applyMigrations } from '@data/db/applyMigrations'
import { describeMigrationRebase, errorChainText } from '@data/db/healMigrationRebase'
import type { DbType } from '@data/db/types'

/**
 * Issue #11: drizzle's migrator is watermark-based (it never compares hashes),
 * so a shipped migration that is re-dated after release re-runs from the top
 * and dies on an object it already created. These tests pin the contract of
 * the guard around that: it is read-only — it names the re-dated migration
 * when the migrator fails and never writes to the database — and it stays
 * silent when only a file's content changed, which the migrator never revisits.
 */

interface Entry {
  idx: number
  when: number
  tag: string
}

const BREAKPOINT = '--> statement-breakpoint'
const W0 = 1_700_000_000_000
const W1 = 1_700_000_100_000
const W2 = 1_700_000_200_000

describe('migration-rebase guard', () => {
  let tempDir: string
  let folder: string
  let sqlite: Database.Database
  let db: DbType

  beforeEach(() => {
    tempDir = mkdtempSync(join(tmpdir(), 'migration-rebase-'))
    folder = join(tempDir, 'migrations')
    mkdirSync(join(folder, 'meta'), { recursive: true })
    sqlite = new Database(join(tempDir, 'test.sqlite'))
    sqlite.pragma('journal_mode = WAL')
    db = drizzle(sqlite)
  })

  afterEach(() => {
    sqlite.close()
    rmSync(tempDir, { recursive: true, force: true })
  })

  const writeMigration = (tag: string, sqlText: string): void => {
    writeFileSync(join(folder, `${tag}.sql`), sqlText)
  }

  const writeJournal = (entries: Entry[]): void => {
    writeFileSync(
      join(folder, 'meta', '_journal.json'),
      JSON.stringify({ version: '7', dialect: 'sqlite', entries }, null, 2)
    )
  }

  /** Exactly what drizzle's migrate() records for an applied migration. */
  const recordApplied = (tag: string, when: number): void => {
    const raw = readFileSync(join(folder, `${tag}.sql`)).toString()
    const hash = createHash('sha256').update(raw).digest('hex')
    sqlite.exec(
      'CREATE TABLE IF NOT EXISTS __drizzle_migrations (id SERIAL PRIMARY KEY, hash text NOT NULL, created_at numeric)'
    )
    sqlite.prepare('INSERT INTO __drizzle_migrations (hash, created_at) VALUES (?, ?)').run(hash, when)
  }

  const appliedRows = (): { hash: string; created_at: number }[] =>
    sqlite.prepare('SELECT hash, created_at FROM __drizzle_migrations ORDER BY rowid ASC').all() as {
      hash: string
      created_at: number
    }[]

  /** Everything the guard could conceivably change. */
  const fingerprint = (): string =>
    JSON.stringify({
      schema: sqlite.prepare('SELECT type, name, sql FROM sqlite_schema ORDER BY type, name').all(),
      applied: appliedRows()
    })

  describe('stays silent where the migrator has nothing to re-run', () => {
    it('returns null on a fresh database (no migrator table)', () => {
      writeMigration('0000_init', 'CREATE TABLE alpha (id integer primary key);')
      writeJournal([{ idx: 0, when: W0, tag: '0000_init' }])

      expect(describeMigrationRebase(db, folder)).toBeNull()
      // The guard must not even create the migrator's table.
      expect(sqlite.prepare("SELECT 1 FROM sqlite_schema WHERE name = '__drizzle_migrations'").get()).toBeUndefined()
    })

    it('returns null when applied rows match the journal', () => {
      writeMigration('0000_init', 'CREATE TABLE alpha (id integer primary key);')
      recordApplied('0000_init', W0)
      writeJournal([{ idx: 0, when: W0, tag: '0000_init' }])

      expect(describeMigrationRebase(db, folder)).toBeNull()
    })

    it('returns null when only a file changed under the same timestamp', () => {
      // The v2.2.67 incident: 0042 shipped in three contents under one
      // timestamp, so upgraded databases record an earlier file revision.
      writeMigration('0000_init', 'CREATE TABLE alpha (id integer primary key);')
      recordApplied('0000_init', W0)
      const recorded = appliedRows()
      writeMigration(
        '0000_init',
        `CREATE TABLE alpha (id integer primary key);${BREAKPOINT}\nALTER TABLE alpha ADD COLUMN note text;`
      )
      writeJournal([
        { idx: 0, when: W0, tag: '0000_init' },
        { idx: 1, when: W1, tag: '0001_beta' }
      ])

      expect(describeMigrationRebase(db, folder)).toBeNull()
      expect(appliedRows()).toEqual(recorded)
    })

    it('returns null when the new timestamp is not above the newest applied one', () => {
      // Below the watermark the migrator never re-runs the entry.
      writeMigration('0000_init', 'CREATE TABLE alpha (id integer primary key);')
      writeMigration('0001_beta', 'CREATE TABLE beta (id integer primary key);')
      recordApplied('0000_init', W0)
      recordApplied('0001_beta', W2)
      writeJournal([
        { idx: 0, when: W1, tag: '0000_init' },
        { idx: 1, when: W2, tag: '0001_beta' }
      ])

      expect(describeMigrationRebase(db, folder)).toBeNull()
    })

    it('returns null when an inserted entry shifted the rows, not re-dated one', () => {
      writeMigration('0000_init', 'CREATE TABLE alpha (id integer primary key);')
      writeMigration('0001_beta', 'CREATE TABLE beta (id integer primary key);')
      writeMigration('0002_gamma', 'CREATE TABLE gamma (id integer primary key);')
      sqlite.exec('CREATE TABLE alpha (id integer primary key); CREATE TABLE gamma (id integer primary key);')
      recordApplied('0000_init', W0)
      recordApplied('0002_gamma', W2)
      // 0001 is new and dated above the watermark; the row beside it is 0002's.
      writeJournal([
        { idx: 0, when: W0, tag: '0000_init' },
        { idx: 1, when: W2 + 5_000, tag: '0001_beta' },
        { idx: 2, when: W2, tag: '0002_gamma' }
      ])

      expect(describeMigrationRebase(db, folder)).toBeNull()
    })

    it('returns null when there are more applied rows than journal entries', () => {
      writeMigration('0000_init', 'CREATE TABLE alpha (id integer primary key);')
      recordApplied('0000_init', W0)
      writeMigration('0001_extra', 'CREATE TABLE beta (id integer primary key);')
      recordApplied('0001_extra', W1)
      writeJournal([{ idx: 0, when: W0, tag: '0000_init' }])

      expect(describeMigrationRebase(db, folder)).toBeNull()
    })

    it('returns null when the journal cannot be read', () => {
      writeMigration('0000_init', 'CREATE TABLE alpha (id integer primary key);')
      recordApplied('0000_init', W0)
      writeFileSync(join(folder, 'meta', '_journal.json'), '{ not json')

      expect(describeMigrationRebase(db, folder)).toBeNull()
    })
  })

  describe('a real re-date', () => {
    beforeEach(() => {
      writeMigration('0000_init', 'CREATE TABLE alpha (id integer primary key);')
      writeMigration('0001_beta', 'CREATE TABLE beta (id integer primary key);')
      sqlite.exec('CREATE TABLE alpha (id integer primary key); CREATE TABLE beta (id integer primary key);')
      recordApplied('0000_init', W0)
      recordApplied('0001_beta', W1)
    })

    it('names the re-dated migration and leaves the database untouched', () => {
      const before = fingerprint()
      writeJournal([
        { idx: 0, when: W1 + 5_000, tag: '0000_init' },
        { idx: 1, when: W1, tag: '0001_beta' }
      ])

      const described = describeMigrationRebase(db, folder)

      expect(described).toContain('0000_init')
      expect(described).toContain(String(W1 + 5_000))
      expect(described).not.toContain('0001_beta')
      expect(fingerprint()).toBe(before)
    })
  })

  describe('through the production migration path on the real chain', () => {
    it('upgrades a database that recorded an earlier file revision without touching it', () => {
      const staged = join(tempDir, 'real-chain')
      cpSync(resolveMigrationsPath(), staged, { recursive: true })
      const journalPath = join(staged, 'meta', '_journal.json')
      const full = JSON.parse(readFileSync(journalPath, 'utf8')) as { entries: Entry[] }
      // The database as the previous release left it: the first 52 entries
      // applied, four newer ones still pending.
      const appliedCount = 52
      expect(full.entries.length).toBeGreaterThan(appliedCount)
      writeFileSync(journalPath, JSON.stringify({ ...full, entries: full.entries.slice(0, appliedCount) }))
      applyMigrations(db, staged)

      // 0042 as first shipped (2.2.54); the database recorded that revision.
      const rebase = full.entries.find((entry) => entry.tag.startsWith('0042'))!
      const earlierRevision = '9d6f8519588650f63310279138a9733d2ad03c4361c323fc50168f6d199bc9c6'
      sqlite.prepare('UPDATE __drizzle_migrations SET hash = ? WHERE created_at = ?').run(earlierRevision, rebase.when)
      writeFileSync(journalPath, JSON.stringify(full))

      // Before this guard was read-only, the heal re-ran 0042 and failed.
      expect(() => applyMigrations(db, staged)).not.toThrow()

      const rows = appliedRows()
      expect(rows).toHaveLength(full.entries.length)
      expect(rows.find((row) => Number(row.created_at) === rebase.when)?.hash).toBe(earlierRevision)
      expect(rows.at(-1)?.hash).toBe(
        createHash('sha256')
          .update(readFileSync(join(staged, `${full.entries.at(-1)!.tag}.sql`)).toString())
          .digest('hex')
      )
    })

    it('names the re-dated migration when the migrator fails, and changes nothing', () => {
      const staged = join(tempDir, 'real-chain')
      cpSync(resolveMigrationsPath(), staged, { recursive: true })
      applyMigrations(db, staged)

      const journalPath = join(staged, 'meta', '_journal.json')
      const journal = JSON.parse(readFileSync(journalPath, 'utf8')) as { entries: Entry[] }
      const at = journal.entries.findIndex((entry) => entry.tag.startsWith('0042'))
      // Issue #11's shape: re-dated past every applied migration, so the
      // watermark makes the migrator re-run the file.
      journal.entries[at].when = journal.entries.at(-1)!.when + 100_000
      writeFileSync(journalPath, JSON.stringify(journal))
      const before = fingerprint()

      expect(() => applyMigrations(db, staged)).toThrow(
        /re-dated after release[\s\S]*0042_agent_history_artifacts_and_mcp[\s\S]*already exists/
      )
      expect(fingerprint()).toBe(before)
    })
  })

  it('reads the SQLite text from the cause chain', () => {
    const error = new Error('Failed query', { cause: new Error('table artifact already exists') })

    expect(errorChainText(error)).toBe('Failed query | table artifact already exists')
    expect(errorChainText('plain')).toBe('plain')
  })
})
