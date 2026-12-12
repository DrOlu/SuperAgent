import { readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { describe, expect, it } from 'vitest'

/**
 * Regression guard for v2.2.65: the heal module imported @logger, whose graph
 * reaches `import { app, ipcMain } from 'electron'`. runMigrations is loaded by
 * the databaseUpgradeWorker utility process, which cannot require('electron'),
 * so the app died at boot with MODULE_NOT_FOUND. Every module in this graph
 * must stay electron-free.
 */

const SRC_DIR = resolve(dirname(fileURLToPath(import.meta.url)), '../../../..')
const ENTRY = resolve(SRC_DIR, 'main/data/db/runMigrations.ts')

// Alias roots as electron.vite.config.ts mainResolveAlias defines them; the
// walk follows these so an indirect @logger dependency is still caught.
const ALIASES: Record<string, string> = {
  '@main': resolve(SRC_DIR, 'main'),
  '@data': resolve(SRC_DIR, 'main/data'),
  '@shared': resolve(SRC_DIR, 'shared'),
  '@application': resolve(SRC_DIR, 'main/core/application/Application'),
  '@logger': resolve(SRC_DIR, 'main/core/logger/LoggerService')
}

const LOGGER_PATH = ALIASES['@logger']

const IMPORT_RE = /^\s*import\s+(?:type\s+)?[^\n]*?['"]([^'"]+)['"]/gm

const resolveFile = (base: string): string | null => {
  for (const candidate of [base, `${base}.ts`, `${base}.tsx`, `${base}.d.ts`, resolve(base, 'index.ts')]) {
    try {
      if (readFileSync(candidate)) return candidate
    } catch {
      // not a file (or a directory): try the next candidate
    }
  }
  return null
}

const resolveSpecifier = (from: string, specifier: string): string | null => {
  if (specifier.startsWith('.')) return resolveFile(resolve(dirname(from), specifier))
  for (const [alias, root] of Object.entries(ALIASES)) {
    if (specifier === alias) return resolveFile(root)
    if (specifier.startsWith(`${alias}/`)) return resolveFile(resolve(root, specifier.slice(alias.length + 1)))
  }
  return null
}

describe('databaseUpgradeWorker import graph', () => {
  it('never reaches electron (or @logger, which reaches it)', () => {
    const visited = new Set<string>()
    const offenders: string[] = []
    const queue = [ENTRY]

    while (queue.length > 0) {
      const file = queue.pop() as string
      if (visited.has(file)) continue
      visited.add(file)
      const source = readFileSync(file, 'utf8')

      // Belt and braces: a hand-written require must not slip past the parse.
      // Comments are skipped so the module documenting this rule stays readable.
      const codeLines = source.split('\n').filter((line) => {
        const trimmed = line.trim()
        return !trimmed.startsWith('//') && !trimmed.startsWith('*') && !trimmed.startsWith('/*')
      })
      if (/require\(\s*['"]electron['"]\s*\)/.test(codeLines.join('\n'))) {
        offenders.push(`${file}: require('electron')`)
      }

      for (const match of source.matchAll(IMPORT_RE)) {
        const statement = match[0]
        const specifier = match[1]
        if (/^\s*import\s+type\b/.test(statement)) continue // erased at compile time
        if (specifier === 'electron') {
          offenders.push(`${file}: imports electron`)
          continue
        }
        const resolved = resolveSpecifier(file, specifier)
        if (!resolved) continue // bare package: no electron exposure, and not our concern here
        if (resolved === LOGGER_PATH) {
          offenders.push(`${file}: imports @logger (${specifier})`)
          continue
        }
        queue.push(resolved)
      }
    }

    expect(offenders).toEqual([])
  })
})
