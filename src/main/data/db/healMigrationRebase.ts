import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

import { sql } from 'drizzle-orm'

import type { DbType } from './types'

// No logger here on purpose: this module runs in the databaseUpgradeWorker utility
// process, which cannot load electron, and @logger imports it (see the import-graph test).

interface JournalEntry {
  idx: number
  when: number
  tag: string
}

/**
 * Name the shipped migrations whose re-date makes drizzle's migrator fail on
 * this database, or return null when that is not what is happening.
 *
 * Read-only by design. An applied row that differs from the shipped file is a
 * supported state: the watermark migrator never revisits an entry whose `when`
 * is unchanged (appliedChain.ts accepts earlier revisions of 0042), and
 * re-running a shipped file duplicates its unguarded backfills. Nothing here
 * repairs the database — a real re-date needs a reviewed one-off repair
 * (issue #11). Never called on the success path.
 */
export function describeMigrationRebase(db: DbType, migrationsFolder: string): string | null {
  try {
    const journalPath = join(migrationsFolder, 'meta', '_journal.json')
    if (!existsSync(journalPath)) return null
    const entries = (JSON.parse(readFileSync(journalPath, 'utf8')) as { entries?: JournalEntry[] }).entries ?? []
    if (!db.get(sql`SELECT 1 FROM sqlite_schema WHERE type = 'table' AND name = '__drizzle_migrations'`)) {
      return null
    }
    const rows = db.all<{ created_at: number }>(sql`SELECT created_at FROM __drizzle_migrations ORDER BY rowid ASC`)
    if (rows.length === 0 || rows.length > entries.length) return null

    const journalWhens = new Set(entries.map((entry) => entry.when))
    const watermark = Math.max(...rows.map((row) => Number(row.created_at)))
    const reDated = entries.slice(0, rows.length).filter((entry, index) => {
      const appliedAs = Number(rows[index].created_at)
      // Above the watermark the migrator re-runs the entry; an applied
      // timestamp absent from the journal means a re-date, not a shift.
      return entry.when > watermark && appliedAs !== entry.when && !journalWhens.has(appliedAs)
    })
    return reDated.length === 0 ? null : reDated.map((entry) => `${entry.tag} (now dated ${entry.when})`).join(', ')
  } catch {
    // A diagnosis must never hide the migrator's own error.
    return null
  }
}

/**
 * drizzle wraps driver errors in DrizzleQueryError ("Failed query: …") and
 * keeps the SQLite text on `cause` — the caller must read the whole chain,
 * not just the wrapper message.
 */
export function errorChainText(error: unknown): string {
  const parts: string[] = []
  let current: unknown = error
  for (let depth = 0; depth < 4 && current; depth += 1) {
    if (current instanceof Error) {
      parts.push(current.message)
      current = (current as Error & { cause?: unknown }).cause
    } else {
      parts.push(String(current))
      break
    }
  }
  return parts.join(' | ')
}
