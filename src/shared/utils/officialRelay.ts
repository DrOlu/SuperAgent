export const OFFICIAL_RELAY_ORIGINS = {
  cn: 'https://superagent-relay.cherryai.com.cn',
  global: 'https://superagent-relay.superagent.ng'
} as const

export function isOfficialRelayOrigin(origin: string) {
  return Object.values<string>(OFFICIAL_RELAY_ORIGINS).includes(origin)
}
