---
description:  API  Node/Python  RPC 
status: draft
date: 2026-09-25
sources:
  - src/main/core/utilityProcess/types.ts
  - src/main/core/utilityProcess/host/processAdapter.ts
  - src/main/core/utilityProcess/protocol/frames.ts
  - src/main/core/lifecycle/event.ts
  - src/main/ai/mcp/oauth/callback.ts
  - src/main/ai/observability/adapters/claudeCode/ClaudeCodeTraceBridgeService.ts
  - pnpm-lock.yaml
---

# Sandbox API Draft

 [Sandbox ](./architecture.md)MXC RPC 

[](./design.md) API[](./backend-options.md)Agent 

 main  API  `sandbox: false` 

 [MXC demo](../../packages/sandbox/README.md) `@microsoft/mxc-sdk@1.1.0` APICLI  `SandboxManager → MxcBackend`2026-10-12 “ RPC ” Unix socket  `mxc-command-v1`Linux  Bubblewrap deny `channel=none` `channel=stdio`  `vscode-jsonrpc`  request/handle `tree: unverified` /SDK  APIschema/

2026-09-25 [](./backend-options.md#23-sandbox-runtime-) RPC  Node/Python 

## 1. 

 2026-09-24  Agent / Harness  Cherry 

|  |  |  |
| --- | --- | --- |
| [Codex sandboxing](https://github.com/openai/codex/blob/main/codex-rs/sandboxing/src/manager.rs)  [exec](https://github.com/openai/codex/blob/main/codex-rs/core/src/exec.rs) | cwdenv  |  |
| [bubblewrap](https://github.com/containers/bubblewrap) [](https://github.com/containers/bubblewrap/blob/main/bwrap.xml) |  |  PID  |
| DSH `@deepseek-ai/dsh-sandbox` / `dsh-sandbox-local` `0.1.2-rc.1` | `confine(argv, policy)`  |  `full/partial`  |
| [vscode-jsonrpc](https://github.com/microsoft/vscode-languageserver-node/tree/main/jsonrpc)  [LSP ](https://github.com/microsoft/language-server-protocol/blob/gh-pages/_specifications/lsp/3.17/specification.md#base-protocol) |  |  JSON-RPC 2.0 + Content-Length  LSP Node  `vscode-jsonrpc`Python  |
|  [Utility Process](../dev/references/utility-process/README.md)  [DSH Bridge](https://github.com/DrOlu/SuperAgent/blob/4454c4d2e0c948c773b13471036ca58e34f8f21b/src/main/ai/runtime/dsh/DshBridgeServer.ts) |  |  renderer IPC  |

`vscode-jsonrpc`  [MessageReader](https://github.com/microsoft/vscode-languageserver-node/blob/main/jsonrpc/src/common/messageReader.ts) reader/transport  RPC DSH 

## 2. 

|  |  |  |
| --- | --- | --- |
|  | `probe``start` `stop` | Cherry main  |
|  |  |  |
|  RPC |  |  |

 `instanceId``ownerId`  owner PTY 

 RPCNode  Python “”“”

 SDK Node/Python  JSON-RPC 

## 3. 

 `AbortSignal` wire protocol

```typescript
interface SandboxSpec {
  ownerId: string
  environmentId: string
  runtimeProfileId: string
  command: {
    executable: string
    args: readonly string[]
    cwd: string
    env: Readonly<Record<string, string>>
  }
  filesystem: {
    read: readonly string[]
    write: readonly string[]
    denyRead: readonly string[]
    denyWrite: readonly string[]
  }
  mounts?: readonly {
    source: string
    target: string
    access: 'read' | 'read-write'
  }[]
  network:
    | { mode: 'deny' }
    | { mode: 'proxy'; targets: readonly { host: string; port: number }[] }
    | { mode: 'unrestricted' }
  channel: 'none' | 'dedicated' | 'stdio'
  limits: SandboxLimits
}

interface SandboxLimits {
  startupTimeoutMs: number
  lifetimeMs?: number
  stopGraceMs: number
  stopTimeoutMs: number
  cleanupTimeoutMs: number
  ioDrainTimeoutMs: number
  ioBufferBytes: number
  outputBytes?: number
  memoryBytes?: number
  processCount?: number
}
```

### 3.1 

- `environmentId`  OS WSL2  API
- `runtimeProfileId`  profileNode/Python 
- `executable``cwd` `args`  shell  PATH  shell  profile 
- `mounts` `source` `target` 
-  sourcetarget  read/write cwd
- 

### 3.2 

2026-09-25 

write  denyRead/denyWrite  glob

 `realpath`  deny 

 ACL[](./design.md#51-)

`env`  `process.env` profile 

### 3.3 

|  |  |
| --- | --- |
| `deny` |  DNS  |
| `proxy` |  host/port  TCPUDP  |
| `unrestricted` |  |

 proxy  IP/port

 API  DNS  `deny`  `unrestricted` 

`proxy` `deny` `unrestricted`  LAN“” IPC 

 `unrestricted`  Cherry  [MCP OAuth ](../../src/main/ai/mcp/oauth/callback.ts) [Claude Code trace bridge](../../src/main/ai/observability/adapters/claudeCode/ClaudeCodeTraceBridgeService.ts) loopback  unrestricted 

`stopTimeoutMs >= stopGraceMs``lifetimeMs` `memoryBytes`  `processCount`  OS CPU API

## 4.  API

```typescript
interface SandboxManager {
  probe(spec: SandboxSpec): Promise<SandboxProbe>
  start(spec: SandboxSpec & { channel: 'none' }, options?: {
    signal?: AbortSignal
    rpc?: never
  }): Extract<SandboxInstance, { channel: 'none' }>
  start(spec: SandboxSpec & { channel: 'dedicated' }, options: {
    signal?: AbortSignal
    rpc: HostRpcBinding
  }): Extract<SandboxInstance, { channel: 'dedicated' }>
  start(spec: SandboxSpec & { channel: 'stdio' }, options: {
    signal?: AbortSignal
    rpc: HostRpcBinding
  }): Extract<SandboxInstance, { channel: 'stdio' }>
}

interface SandboxProbeDetails {
  environment: { id: string; kind: 'native'; os: 'macos' | 'linux' | 'windows' }
  checks: readonly {
    feature: string
    status: 'supported' | 'unsupported' | 'unknown'
    reason?: string
  }[]
  requirements: readonly { code: string; message: string; adminRequired: boolean }[]
}

type SandboxProbe = SandboxProbeDetails & (
  | { status: 'ready'; backend: { id: string; version: string }; policyPreview: EffectivePolicy }
  | { status: 'setup-required' | 'unavailable'; backend: { id: string; version: string } | null;
      policyPreview?: EffectivePolicy }
)

interface EffectivePolicy {
  runtimeProfile: { id: string; version: string }
  filesystem: SandboxSpec['filesystem']
  mounts: NonNullable<SandboxSpec['mounts']>
  network: SandboxSpec['network']
  runtimeAccess: readonly { resource: string; access: string; reason: string }[]
  limits: SandboxLimits
  channel: SandboxSpec['channel']
}

interface SandboxInstanceBase {
  readonly id: string
  readonly ownerId: string
  readonly ready: Promise<{ backendId: string; effectivePolicy: EffectivePolicy }>
  readonly completion: Promise<SandboxCompletion>
  readonly stderr: AsyncIterable<Uint8Array>
  snapshot(): { state: 'starting' | 'running' | 'stopping' | 'stopped' | 'failed'; lastCompletion?: SandboxCompletion }
  stop(): Promise<SandboxCompletion>
}

interface SandboxInput {
  write(data: Uint8Array): Promise<void>
  end(): Promise<void>
}

type SandboxInstance = SandboxInstanceBase & (
  | { readonly channel: 'none'; readonly stdin: SandboxInput;
      readonly stdout: AsyncIterable<Uint8Array>; readonly rpc: null }
  | { readonly channel: 'dedicated'; readonly stdin: SandboxInput;
      readonly stdout: AsyncIterable<Uint8Array>; readonly rpc: RpcPeer }
  | { readonly channel: 'stdio'; readonly stdin: null; readonly stdout: null; readonly rpc: RpcPeer }
)

interface SandboxCompletion {
  reason: 'exited' | 'stopped' | 'cancelled' | 'limit' | 'startup-error' | 'channel-error'
  target: { status: 'not-started' | 'exited' | 'unknown'; exitCode?: number; signal?: string }
  tree: 'gone' | 'unknown'
  cleanup: 'complete' | 'incomplete'
  issues: readonly { code: string; message: string; resourceId?: string }[]
}
```

### 4.1 

`probe`  spec //DNS IPC unknown/unsupported  status  ready backend=nullready  startupTimeoutMs 

 check  spec [](./backend-options.md#21-) supportedDNS  unsupported readyreason  partial  ready  policyPreview 

start  channel  binding  channel RPC  RpcPeer ready JavaScript 

`start`  `ready`  rejection`start`  OS 

`ready`  RPC  ready  ready

`signal`  stop  RPC  signal RPC 

### 4.2 

- `none` / `dedicated` `stdio`  stdin/stdout  RPC stdin/stdout  nullstderr  stdin/stdout  dedicated
-  stdout/stderr `ioBufferBytes`  `outputBytes`  RPC 
- `stdin.write` `end` 
-  tree=gone
- `completion` / resolve reject`ready`  completion tree=gone  cleanup=complete  stopped failed 
- `stop()`  stop  stop  stop / snapshot  completion
-  incomplete

## 5.  RPC API

```typescript
type JsonValue = null | boolean | number | string | JsonValue[] | { [key: string]: JsonValue }
type JsonObject = { [key: string]: JsonValue }
interface Disposable { dispose(): void }
interface Validator<T> { parse(value: unknown): T }
interface RpcMethod<I extends JsonObject, O extends JsonValue> {
  name: string
  input: Validator<I>
  output: Validator<O>
}
interface RpcEvent<T extends JsonObject> { name: string; data: Validator<T> }
interface RpcContext { requestId: string; signal: AbortSignal }
type RpcOutcome = 'not-dispatched' | 'unknown' | 'response-received'
type RpcLocalErrorCode = 'NOT_READY' | 'INVALID_INPUT' | 'INVALID_RESULT' | 'SERIALIZATION_FAILED'
  | 'TIMEOUT' | 'CANCELLED' | 'DISCONNECTED' | 'BUSY' | 'PROTOCOL_ERROR'
type RpcError = Error & { readonly outcome: RpcOutcome } & (
  | { readonly source: 'local'; readonly code: RpcLocalErrorCode }
  | { readonly source: 'remote'; readonly code: number }
)
declare function isRpcError(value: unknown): value is RpcError

interface RpcPeer {
  request<I extends JsonObject, O extends JsonValue>(method: RpcMethod<I, O>, input: I,
    options?: { signal?: AbortSignal; timeoutMs?: number }): Promise<O>
  handle<I extends JsonObject, O extends JsonValue>(method: RpcMethod<I, O>,
    handler: (input: I, context: RpcContext) => Promise<O>): Disposable
  notify<T extends JsonObject>(event: RpcEvent<T>, data: T): Promise<void>
  on<T extends JsonObject>(event: RpcEvent<T>, listener: (data: T) => undefined): Disposable
}
interface HostRpcBinding {
  configure: (peer: RpcPeer) => undefined
  authorize(context: {
    instanceId: string; ownerId: string
    kind: 'request' | 'notification'; method: string; params: JsonObject
  }): Promise<boolean>
  limits: {
    maxFrameBytes: number
    maxHeaderBytes: number
    maxBufferedBytes: number
    maxActiveRequests: number
    maxActiveHandlers: number
    maxNotificationsPerSecond: number
    defaultRequestTimeoutMs: number
    frameTimeoutMs: number
  }
}
```

`configure`  handlers`channel=none`  rpc binding binding ready  request/notify  params `authorize`  false 

 →  →  →  →  handler →  →  Map TS Validator Python  schema schema 

`handle` `on`  rejection handler `notify`  request

configure/listener  undefined  void async configure  undefined  ready  peer listener  Promise/thenable rejection  request handler

RPC `maxBufferedBytes`  handler `maxActiveRequests` `maxActiveHandlers`  handler BUSY handler 

### 5.1  v1

 JSON-RPC 2.0 ASCII header + UTF-8 JSON body

```text
Content-Length: <UTF-8 body >\r\n
\r\n
{"jsonrpc":"2.0","id":"h:1","method":"example.compute","params":{"value":7}}
```

 CRLF batch JSON  paramsparams  JSON  null JS schema 

Content-Length header  body  append Content-Type  UTF-8 JSON header frameTimeout 

 ID  `h:<>` `c:<>` ID ID  ID 

### 5.2 

1. dedicated stdio 
2.  handlers  `sandbox.hello` params  `{ version: 1, credential?: string }` argv
3.  `{ version: 1, limits: ... }` owner/PID  credential
4.  `sandbox.ready`  ready startupTimeout 

`limits`  RPC  hello  hello  `sandbox.*`  `$/` 

 reconnectRPC EOF handler 

 `sandbox.shutdown`params  `{}` handler hello/ready  stop 

### 5.3 

 `$/cancelRequest` params  `{ id: "h:1" }`  ID JSON-RPC  handler  signalPython 

 request  timeout  defaultRequestTimeoutMs  handler handler  stop RPC  kill

|  | JSON-RPC code |  |
| --- | --- | --- |
|  /  | -32601 / -32602 | handler  |
|  | -32001 | handler  |
|  | -32002 |  handler  |
|  | -32800 |  |
| handler  | -32010 |  |
|  | -32600 / -32603 |  |

 readyRPC  `outcome: 'not-dispatched' | 'unknown' | 'response-received'`// unknown handler  response-received“” request 

request/notify  RpcError  catch  isRpcError  unknownPromise source/code  JSON-RPC outcome  remote/code response-received  API

 JSON-RPC response

## 6. 

 RPC  spec [](./design.md#11--demo-) ProcessAdapter 

```typescript
interface SandboxBackend {
  probe(spec: SandboxSpec): Promise<SandboxProbe>
  launch(instanceId: string, spec: SandboxSpec): BackendLease
}
interface BackendLease {
  started: Promise<{ effectivePolicy: EffectivePolicy }>
  targetExit: Promise<SandboxCompletion['target']>
  stdin: SandboxInstance['stdin']
  stdout: SandboxInstance['stdout']
  stderr: SandboxInstance['stderr']
  channel: { input: AsyncIterable<Uint8Array>; write(data: Uint8Array): Promise<void> } | null
  terminate(options: { graceMs: number; timeoutMs: number }): Promise<'gone' | 'unknown'>
  cleanup(options: { timeoutMs: number }): Promise<{
    status: 'complete' | 'incomplete'; issues: SandboxCompletion['issues']
  }>
}
```

lease  OS  started  lease `terminate` 

`started`  launcher  RPC`targetExit` `terminate`  POSIX kill  Windows kill  targetExit unknown

dedicated stdio none  channel=null RPC  dispose  inherited handle  FDpipe 

 launch probe start  WSL2 

## 7. Node / Python 

 SDK

 `example.double` `example.compute`

```typescript
const instance = sandbox.start({ ...spec, channel: 'dedicated' }, {
  rpc: {
    limits: rpcLimits,
    configure: (peer) => {
      peer.handle(doubleMethod, async ({ value }, { signal }) => {
        signal.throwIfAborted()
        return { value: value * 2 }
      })
      return undefined
    },
    authorize: async ({ method }) => method === 'example.double'
  }
})
try {
  await instance.ready
  const result = await instance.rpc.request(computeMethod, { value: 7 })
  //  { value: 15 }
} finally {
  const stopped = await instance.stop()
  //  tree=unknown  cleanup=incomplete
}
```

`doubleMethod`  `computeMethod`  `{ value: number }`  schema authorize  dedicated network=deny stdio  RPC  stdin/stdout  null

Node 

```typescript
const connection = connectSandboxRpcFromBootstrap({
  configure(peer) {
    peer.handle(computeMethod, async ({ value }, { signal }) => {
      const doubled = await peer.request(doubleMethod, { value }, { signal })
      return { value: doubled.value + 1 }
    })
    return undefined
  }
})
await connection.closed
```

Python  schema

```python
async def configure(peer):
    async def compute(params, context):
        doubled = await peer.request(
            double_method, {"value": params["value"]},
            cancellation=context.cancellation,
        )
        return {"value": doubled["value"] + 1}

    peer.handle(compute_method, compute)

await serve_sandbox_rpc_from_bootstrap(configure)
```

 hello/readyPython CPU Node  Python 

## 8. 

 code`INVALID_SPEC``BACKEND_UNAVAILABLE``SETUP_REQUIRED``POLICY_UNSUPPORTED``START_FAILED``START_TIMEOUT``CANCELLED``LIMIT_EXCEEDED``CHANNEL_FAILED``TERMINATION_UNCONFIRMED``CLEANUP_FAILED` instanceId completion/snapshot  RPC  sandbox 

|  |  |
| --- | --- |
|  Node/Python  |  RPC |
|  |  A  B ID  |
|  | DNS  |
|  |  renderer  |
| API  | ready  channel/binding  outcome  configure  rejection |
|  | / |
|  |  BUSY/ |
| / |  owner ready  completion  |
|  |  unknown/incomplete stop  |
|  |  |
| Windows  | / UAC |



[](./backend-options.md#53-) macOS  `packages/sandbox` Node/Python RPC Linux  Windows /[demo ](./design.md#11--demo-) OS mock 

RPC  reader Windows API 
