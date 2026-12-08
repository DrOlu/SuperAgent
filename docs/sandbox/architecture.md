---
description:  MXC  RPC
status: implemented
date: 2026-10-22
sources:
  - packages/sandbox/package.json
  - packages/sandbox/src/types.ts
  - packages/sandbox/src/host/SandboxManager.ts
  - packages/sandbox/src/host/instance.ts
  - packages/sandbox/src/backends/mxc/MxcBackend.ts
  - packages/sandbox/src/backends/mxc/policy.ts
  - packages/sandbox/src/backends/mxc/lease.ts
  - packages/sandbox/src/rpc/peer.ts
  - packages/sandbox/src/backends/mxc/proxy.ts
  - packages/sandbox/src/diagnostics
  - packages/sandbox/src/cli/lab.ts
  - src/main/services/SandboxService.ts
  - src/main/services/SandboxDiagnosticsService.ts
  - src/main/ai/runtime/piDurable/durableSandbox.ts
  - src/shared/ipc/schemas/sandbox.ts
  - src/renderer/components/sandbox/SandboxDialog.tsx
---

# Sandbox 

**Cherry  RPCMXC **  `@cherrystudio/sandbox`  macOS Seatbelt  Windows ProcessContainerCLI Windows  deny  Seatbelt C supervisor 

 private `0.0.1` Cherry Electron  `SandboxService` `WindowManager`  `MXC_FFI_DIR``SandboxManager`  spec  →  `SandboxDiagnosticsService``@DependsOn(['SandboxService', 'WindowManager'])` IPC JavaScript Pi Durable  overlay  Agent Cherry Support `probe(spec)` / `start(spec)`  Bash  [tool-approval](../dev/references/ai/tool-approval.md#shell-sandbox)Electron 45.2.2  Node 24 Windows [design](./design.md)[api](./api.md)[ README](../../packages/sandbox/README.md)

 IPC  Electron  Node  30  64 KiB  renderer  owner CommonJS  32,768  Windows SDK  Koffi  `MXC_FFI_DIR`  Python  RPC  guest

 RPCRPC  URL  URL “”

“” `sandbox.run`  `EACCES` / `EPERM`  `inconclusive`

 `sandbox.request`  RPC  HTTP(S) URL  64  URL renderer owner RPC  `compute(value) → host.double(value) → +1` HTTP/HTTPS  GET TLS  4 KiB 

 `sandbox.diagnose` RPC  A  B 30  SandboxService 

 HTTP  host/port CONNECT / OS macOS Windows  HTTP/CONNECT HTTPS 

## 1. 

```mermaid
flowchart TB
    subgraph Host[]
        Caller[CLI ] --> Manager[SandboxManager]
        Manager --> Instance[]
        Manager --> Backend[MxcBackend]
        Backend --> Policy[SandboxSpec  MXC ]
        Backend --> Lease[BackendLease]
        Policy --> Lease
        Lease --> SDK[MXC Node SDK /  FFI]
        Lease --> Proxy[ HTTP/CONNECT ]
        Manager --> RPC[RpcPeer / vscode-jsonrpc]
        Methods[] <--> RPC
    end
    subgraph Target[Seatbelt / ProcessContainer / Bubblewrap ]
        Guest[Node / Python / ]
    end
    SDK -->|| Guest
    RPC <-->|stdin / stdoutJSON-RPC| Guest
    Guest -->|stderr| Lease
    Guest -->|macOS proxy | Proxy
```

`@microsoft/mxc-sdk@1.1.0` Cherry  MXC CLI OS 

RPC  `vscode-jsonrpc@9.0.3` MXC  RPC  lease Node  MXC SDK API 

## 2. 

|  |  |
| --- | --- |
| [SandboxManager](../../packages/sandbox/src/host/SandboxManager.ts) |  ID RPC`dispose()`  |
| [instance](../../packages/sandbox/src/host/instance.ts) |  ready/completion |
| [MxcBackend](../../packages/sandbox/src/backends/mxc/MxcBackend.ts) |  macOS Seatbelt / Windows ProcessContainer / Linux BubblewrapNode  Windows  lease |
| [policy](../../packages/sandbox/src/backends/mxc/policy.ts) |  `SandboxSpec`  MXC `ContainerRequest` |
| [lease](../../packages/sandbox/src/backends/mxc/lease.ts) |  `MxcProcess` spawn/wait/kill/dispose I/O  |
| [proxy](../../packages/sandbox/src/backends/mxc/proxy.ts) |  host/port  DNS  |
| [diagnostics](../../packages/sandbox/src/diagnostics/run.ts) |  manager  |
| [RpcPeer](../../packages/sandbox/src/rpc/peer.ts) |  JSON-RPC  |
| [CLI](../../packages/sandbox/src/cli/lab.ts) |  manager |

 `SandboxManager``/types` `/rpc`  `createRpcPeer` `/diagnostics`  guest  RPC  lease Agent 

## 3. 

 `SandboxSpec` `ownerId`manager `ownerId`  ID 

`probe(spec)`  SDK `start(spec)` 

 `environmentId: native``runtimeProfileId: mxc-command-v1``network.mode: deny`macOS  `proxy`

|  | MXC  |
| --- | --- |
| executable + args | macOS  POSIX  `exec`Windows  CRT  |
| cwd / env | cwd env Windows  SYSTEMROOT  cwd  LOCALAPPDATA |
| read / write |  readonlyPaths / readwritePaths |
| denyRead | macOS  deniedPathsWindows  |
| denyWrite | macOS  readonlyPaths read/write Windows  |
| network deny | ingress  egress  Unix socket  |
| network proxy | macOS egress  host/port  HTTP/CONNECTWindows  |

 `proxy-chain` lease  `ipaddr.js`  Clash/Surge TUN fake-IP  `198.18.0.0/15` IP  `upstreamProxyUrl`  IP  `effectivePolicy`  `proxy-chain`  DNS  DNS  `effectivePolicy.limitations` CONNECT  TCP  TLS MXC 

MXC `effectivePolicy.runtimeAccess` `limitations` Unix socket2026-10-12 

Windows  SDK  AppContainer/DACL ACLNode/Python  Win32k `ui.disable: false`UI 23H2  Job Windows SDK 1.0.0  deny  denyRead/denyWrite  POLICY_UNSUPPORTED

Tier 3 AppContainer/DACL  setup:windows  CI Null probe  setup-required GitHub  windows-11-arm Windows 11 24H2+ BaseContainer  public probe Windows Server  CI gate Tier 323H2 x64  ARM64 

## 4.  RPC



|  |  |  |
| --- | --- | --- |
| `channel: none` | stdinstdoutstderrrpc  null | CLI  |
| `channel: stdio` | RpcPeerstderr stdin/stdout  null | stdin/stdout  JSON-RPC 2.0 + Content-Length stderr |

RPC  `configure(peer)`  `authorize({ instanceId, ownerId, method, params })` TypeScript 

 Node/Python 

```mermaid
sequenceDiagram
    participant Caller as 
    participant Host as  RpcPeer
    participant Guest as  RpcPeer
    Caller->>Guest: compute({value: 20})
    Guest->>Host: double({value: 20})
    Host->>Host:  authorize
    Host-->>Guest: {value: 40}
    Guest-->>Caller: {value: 41}
```

Node  `/rpc` Python  SDKPython  RPC 

 peer  `BoundedMessageReader`  `BoundedMessageWriter`  `RpcLimits` 4 MiB 4 KiB 8 MiB 64 /handler30  handler 10 1000 / `notify`/`on` `requestStream`/`handleStream`  `RpcError` `outcome: 'not-dispatched' | 'unknown' | 'response-received'``channel: 'stdio'`  `stdout` RPC  `outputBytes`  `stderr` 

 `outcome: 'not-dispatched'` `outcome: 'unknown'``timeoutMs`  `1..2147483647`  Node  1ms

## 5. 

`start()`  `ready`  RPC`channel: 'stdio'`  `ready`  MXC  guest  `sandbox.hello` → `sandbox.ready`  `startupTimeoutMs`  `sandbox.shutdown`  `lease.terminate`  `stopGraceMs` `child.kill()`

 `starting`  `running` `stop()`  `stopping` terminate  cleanup `stopped` `failed`manager `completion`  `stop()`  `snapshot().lastCompletion` 

`target: not-started` `ready`  `startup-error` `OUTPUT_TRUNCATED` manager [](../../.agents/notes/implemented/bug-fix/2026-10-18-sandbox-pending-resources.md)

 EOF stdout/stderr EOF  `ioDrainTimeoutMs`  `cleanupTimeoutMs`  SDK  `OUTPUT_TRUNCATED`

|  |  |
| --- | --- |
| target |  |
| tree | `gone`  MXC  `unverified``unknown`  |
| cleanup |  SDK  |
| issues |  |

`tree: unverified`  `cleanup: complete` `stopGraceMs``stopTimeoutMs`I/O `cleanupTimeoutMs`  SDK `dispose()`

## 6. 

|  |  |
| --- | --- |
| macOS  deny |  MXC Seatbelt |
| CLI  API  | CLI  |
| Node / Python  |  |
| Windows  RPC |  ProcessContainerloopback ACL  detached  BaseContainer demo  |
| Linux | MXC Bubblewrapdeny CLI  stdio RPC  Bubblewrap 0.5.0+  user namespace Ubuntu CI  macOS  |
| /unrestricted  Windows proxy |  |
| macOS  | HTTP/CONNECT  TLS  |
| Electron  | Electron 44.9.3 / Node 24.22.0Windows  ASAR  |
| Durable API |  |

[ README](../../packages/sandbox/README.md#tests)[](./backend-options.md)
