import { setupTestDatabase } from '@test-helpers/db'
import { mockMainLoggerService } from '@test-mocks/MainLoggerService'
import { and, eq } from 'drizzle-orm'
import { beforeEach, describe, expect, it } from 'vitest'

import { preferenceTable } from '@data/db/schemas/preference'
import { userModelTable } from '@data/db/schemas/userModel'
import { userProviderTable } from '@data/db/schemas/userProvider'
import {
  CherryAiDefaultModelSeeder,
  DEFAULT_MODEL_PREFERENCE_KEYS
} from '@data/db/seeding/seeders/cherryaiDefaultModelSeeder'
import { generateOrderKeyBetween } from '@data/services/utils/orderKey'
import {
  CHERRY_CLOUD_PROVIDER_ID,
  CHERRYAI_API_BASE_URL,
  CHERRYAI_DEFAULT_MODEL_CONTEXT_WINDOW,
  CHERRYAI_DEFAULT_MODEL_ID,
  CHERRYAI_DEFAULT_UNIQUE_MODEL_ID,
  CHERRYAI_PROVIDER_ID
} from '@shared/data/presets/cherryai'
import { createUniqueModelId, ENDPOINT_TYPE } from '@shared/data/types/model'

/**
 * FORK-OWNED TEST — preserved across upstream syncs by
 * .github/workflows/sync-and-release.yml ("Save preserved files" →
 * "Replace tree with upstream"). Upstream's copy of this suite expects
 * default-model preferences to be strictly preserved, but SuperAgent's
 * seeder deliberately repoints preferences whose target model row no
 * longer exists (the legacy "qwen" 403 fix — see
 * repointDeadDefaultModelPreferencesTx). This version asserts the fork's
 * semantics: live references are preserved, dead ones are repointed to
 * the gateway default.
 */

describe('CherryAiDefaultModelSeeder', () => {
  const dbh = setupTestDatabase()

  beforeEach(() => {
    mockMainLoggerService.warn.mockClear()
  })

  async function readPreferenceValue(key: string) {
    const [preference] = await dbh.db
      .select()
      .from(preferenceTable)
      .where(and(eq(preferenceTable.scope, 'default'), eq(preferenceTable.key, key)))
      .limit(1)
    return preference?.value
  }

  it('seeds branded CherryAI providers, Qwen model, and missing default model preferences', async () => {
    new CherryAiDefaultModelSeeder().run(dbh.db)

    const [provider] = await dbh.db
      .select()
      .from(userProviderTable)
      .where(eq(userProviderTable.providerId, CHERRYAI_PROVIDER_ID))
      .limit(1)
    const [model] = await dbh.db
      .select()
      .from(userModelTable)
      .where(eq(userModelTable.id, CHERRYAI_DEFAULT_UNIQUE_MODEL_ID))
      .limit(1)
    const [cloudProvider] = await dbh.db
      .select()
      .from(userProviderTable)
      .where(eq(userProviderTable.providerId, CHERRY_CLOUD_PROVIDER_ID))
      .limit(1)

    expect(provider).toMatchObject({
      providerId: CHERRYAI_PROVIDER_ID,
      presetProviderId: CHERRYAI_PROVIDER_ID
    })
    expect(provider?.endpointConfigs?.[ENDPOINT_TYPE.OPENAI_CHAT_COMPLETIONS]?.baseUrl).toBe(CHERRYAI_API_BASE_URL)
    expect(cloudProvider).toMatchObject({
      providerId: CHERRY_CLOUD_PROVIDER_ID,
      presetProviderId: CHERRYAI_PROVIDER_ID,
      defaultChatEndpoint: ENDPOINT_TYPE.ANTHROPIC_MESSAGES
    })
    expect(model).toMatchObject({
      id: CHERRYAI_DEFAULT_UNIQUE_MODEL_ID,
      providerId: CHERRYAI_PROVIDER_ID,
      modelId: CHERRYAI_DEFAULT_MODEL_ID,
      contextWindow: CHERRYAI_DEFAULT_MODEL_CONTEXT_WINDOW
    })
  })

  it('does not overwrite preferences referencing an existing model, repoints dead ones', async () => {
    // Seed the provider + default model first so the extra row below can
    // satisfy the user_provider FK.
    new CherryAiDefaultModelSeeder().run(dbh.db)

    // A preference pointing at a model row that EXISTS must be left alone.
    const aliveUniqueModelId = createUniqueModelId(CHERRYAI_PROVIDER_ID, 'typesafe/other-router')
    await dbh.db.insert(userModelTable).values({
      id: aliveUniqueModelId,
      providerId: CHERRYAI_PROVIDER_ID,
      modelId: 'typesafe/other-router',
      name: 'Other Router',
      capabilities: [],
      supportsStreaming: true,
      orderKey: generateOrderKeyBetween(null, null)
    })

    // Repoint the just-seeded preferences at our test values: one alive,
    // two dangling (model rows gone — e.g. the legacy "qwen" removed by
    // the 403 fix, or a synced model that disappeared — must be repointed
    // to the always-valid gateway default).
    const setPreference = (key: string, value: string) =>
      dbh.db
        .update(preferenceTable)
        .set({ value })
        .where(and(eq(preferenceTable.scope, 'default'), eq(preferenceTable.key, key)))
    await setPreference('chat.default_model_id', aliveUniqueModelId)
    await setPreference('feature.quick_assistant.model_id', 'openai::gpt-4o')
    await setPreference('feature.translate.model_id', 'google::gemini-2.5-flash')

    new CherryAiDefaultModelSeeder().run(dbh.db)

    expect(await readPreferenceValue('chat.default_model_id')).toBe(aliveUniqueModelId)
    expect(await readPreferenceValue('feature.quick_assistant.model_id')).toBe(CHERRYAI_DEFAULT_UNIQUE_MODEL_ID)
    expect(await readPreferenceValue('feature.translate.model_id')).toBe(CHERRYAI_DEFAULT_UNIQUE_MODEL_ID)
  })

  it('preserves existing null default model preferences', async () => {
    await dbh.db.insert(preferenceTable).values(
      DEFAULT_MODEL_PREFERENCE_KEYS.map((key) => ({
        scope: 'default',
        key,
        value: null
      }))
    )

    new CherryAiDefaultModelSeeder().run(dbh.db)

    for (const key of DEFAULT_MODEL_PREFERENCE_KEYS) {
      expect(await readPreferenceValue(key)).toBeNull()
    }
  })

  it('preserves existing empty default model preferences', async () => {
    await dbh.db.insert(preferenceTable).values(
      DEFAULT_MODEL_PREFERENCE_KEYS.map((key) => ({
        scope: 'default',
        key,
        value: ''
      }))
    )

    new CherryAiDefaultModelSeeder().run(dbh.db)

    for (const key of DEFAULT_MODEL_PREFERENCE_KEYS) {
      expect(await readPreferenceValue(key)).toBe('')
    }
  })

  it('preserves an existing CherryAI provider row', async () => {
    await dbh.db.insert(userProviderTable).values({
      providerId: CHERRYAI_PROVIDER_ID,
      presetProviderId: CHERRYAI_PROVIDER_ID,
      name: 'Renamed CherryAI',
      orderKey: generateOrderKeyBetween(null, null)
    })

    new CherryAiDefaultModelSeeder().run(dbh.db)

    const [provider] = await dbh.db
      .select()
      .from(userProviderTable)
      .where(eq(userProviderTable.providerId, CHERRYAI_PROVIDER_ID))
      .limit(1)
    const [model] = await dbh.db
      .select()
      .from(userModelTable)
      .where(eq(userModelTable.id, CHERRYAI_DEFAULT_UNIQUE_MODEL_ID))
      .limit(1)

    expect(provider?.name).toBe('Renamed CherryAI')
    expect(model?.id).toBe(CHERRYAI_DEFAULT_UNIQUE_MODEL_ID)
  })

  async function insertDefaultModel(contextWindow: number | null) {
    new CherryAiDefaultModelSeeder().run(dbh.db)
    await dbh.db
      .update(userModelTable)
      .set({ contextWindow })
      .where(eq(userModelTable.id, CHERRYAI_DEFAULT_UNIQUE_MODEL_ID))
  }

  async function readDefaultModelContextWindow() {
    const [model] = await dbh.db
      .select({ contextWindow: userModelTable.contextWindow })
      .from(userModelTable)
      .where(eq(userModelTable.id, CHERRYAI_DEFAULT_UNIQUE_MODEL_ID))
      .limit(1)
    return model?.contextWindow
  }

  it('backfills the context window on a default model seeded without one', async () => {
    await insertDefaultModel(null)

    new CherryAiDefaultModelSeeder().run(dbh.db)

    expect(await readDefaultModelContextWindow()).toBe(CHERRYAI_DEFAULT_MODEL_CONTEXT_WINDOW)
  })

  it('keeps a context window the user already set on the default model', async () => {
    await insertDefaultModel(32_768)

    new CherryAiDefaultModelSeeder().run(dbh.db)

    expect(await readDefaultModelContextWindow()).toBe(32_768)
  })
})
