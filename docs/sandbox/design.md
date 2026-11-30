---
description: 
status: draft
date: 2026-09-29
sources:
  - src/main/core/utilityProcess/types.ts
  - src/main/core/utilityProcess/host/processAdapter.ts
  - src/main/core/utilityProcess/host/electronProcessAdapter.ts
  - src/main/core/utilityProcess/protocol/frames.ts
  - src/main/ipc/IpcRouter.ts
  - src/main/ipc/IpcApiService.ts
  - src/shared/ipc/types.ts
---

# Sandbox Design Draft

 [Sandbox ](./architecture.md)MXC RPC 

 [proposal](./proposal.md) APIAgent  Durable API2026-09-24

[API ](./api.md) RPC API 

## 2026-10-12 demo 

 MXC RPCCLI RPC  demo  MXC Unix socket  unavailable/

 [ README](../../packages/sandbox/README.md)“”Windows/Linux RPC  Electron 

## 1. 

-  macOS WindowsLinux Agent 
-  main 
- 
-  RPC over  IPCRPC IPC 
-  Node/Python 
- “”
-  Agent  workflow 
- Windows 



[](./backend-options.md) WSL2 Windows  `packages/sandbox` [ 11 ](#11--demo-)

2026-09-25  RPC  Cherry API/RPC  [sandbox-runtime ](./backend-options.md#23-sandbox-runtime-)

## 2. 

|  |  |  |
| --- | --- | --- |
|  |  |  |
|  |  | Agent  |
|  |  |  |
|  |  |  |

Agent  Agent  owner RPC  ID

ACL  PID 

Windows 

### 2.1 



|  |  |
| --- | --- |
|  |  |
|  |  |

 RPC RPC  ID 

 ID 

## 3. 



|  |  |  |
| --- | --- | --- |
| [Utility Process](../dev/references/utility-process/README.md) |  RPC definition  |  schema  |
| [ProcessAdapter](../../src/main/core/utilityProcess/host/processAdapter.ts) |  frame  Electron MessagePort |  launcher  |
| [IpcApi](../dev/references/ipc/README.md) |  Electron sender `IpcContext`  |  `senderId: null`  |

 ProcessHost

 owner  IpcApi  renderer IPC 

 [lifecycle](../dev/references/lifecycle/README.md) [](../../src/main/core/paths/README.md)  `loggerService`

## 4. 

 TypeScript  [API ](./api.md#4--api)

|  |  /  |  |
| --- | --- | --- |
|  |  →  |  |
|  |  ownercwd →  |  |
|  |  |  |
|  |  →  |  |

 shell

RPC  Agent  RPC stdinstdoutstderr 

 `ready` 

## 5. 



|  |  |
| --- | --- |
|  |  |
|  | DNS  `network: true` |
|  |  socketpipe[](./backend-options.md#21-) |
|  |  |
|  |  |



“”

Windows  UAC

### 5.1 

-  RPC  Agent 
-  `realpath`
- ACL Windows  UNC/ I/O
-  shell Agent  Agent 
-  renderer  preload/IpcApi  UI[Electron ](https://www.electronjs.org/docs/latest/tutorial/security)



## 6. 

### 6.1 

 RPC over  IPCRPC  IPC 

|  |  |
| --- | --- |
|  |  RPC JSON-RPC |
|  |  macOS / Linux  Unix domain socketWindows  named pipe localhost HTTP / TCP  |
|  |  IpcApi |

[Node net](https://nodejs.org/api/net.html#ipc-support)  IPC Windows  pipe 

 [DSH Bridge](https://github.com/DrOlu/SuperAgent/blob/4454c4d2e0c948c773b13471036ca58e34f8f21b/src/main/ai/runtime/dsh/DshBridgeServer.ts) [](https://github.com/DrOlu/SuperAgent/blob/4454c4d2e0c948c773b13471036ca58e34f8f21b/packages/dsh-bridge/src/protocol.ts) socket / named pipe  JSON-RPC DSH 

Windows 

Linux  socket  RPC over  IPC  socket[](./backend-options.md)

[Electron utilityProcess](https://www.electronjs.org/docs/latest/api/utility-process)  MessagePort stdin[Node child_process](https://nodejs.org/api/child_process.html)  IPC  OS launcher  Electron 

[API ](./api.md#51--v1) JSON-RPC 2.0 + Content-Length [vscode-jsonrpc](https://github.com/microsoft/vscode-languageserver-node/blob/main/jsonrpc/README.md)  Node  lockfile  `8.2.0` 

 wire format localhost HTTP  monkey patch Node API 

### 6.2 

- 
- 
- TypeScript  schema
-  handler 
- 
-  owner  ID



```mermaid
sequenceDiagram
    participant Main as 
    participant Bridge as 
    participant Plugin as 
    Main->>Bridge: 
    Bridge->>Plugin:  A
    Plugin->>Bridge:  B
    Bridge->>Bridge: 
    Bridge->>Main: 
    Main-->>Bridge: 
    Bridge-->>Plugin:  B
    Plugin-->>Bridge:  A
    Bridge-->>Main: 
```



### 6.3 

 RPC  handler

“”“”



### 6.4 

 API  TypeScript

 `AbortSignal`[API ](./api.md#5--rpc-api) Node/Python  SDK

 Node  Python“ A →  B →  B →  A”

 Python  `analyze({ recordId })`Python  `records.read({ id })` Python  API

## 7. 

 `starting → running → stopping → stopped` `failed``failed` 

1. 
2. 
3. 
4. 
5. 
6. 

 JavaScript 

## 8. 

[API ](./api.md#8-)

|  |  |  |
| --- | --- | --- |
|  /  |  |  |
|  |  |  |
|  /  |  |  |
|  |  |  |
|  /  /  |  |  |
|  |  |  |

## 9. 

|  |  |  |
| --- | --- | --- |
| Windows  |  |  |
|  |  RPC over  IPC |  Unix domain socket / Windows named pipeJSON-RPC  durable  |
|  |  |  |
|  Utility Process  IpcApi  |  |  launcher  |
|  RPC  |  |  |
|  API  |  API  |  Node/Python  |
|  |  macOSWindowsLinux WSL2 | Windows  |
|  demo |  `packages/sandbox`RPC  |  macOS  RPC  11  |
| Windows  |  UAC  |  UAC  |
|  |  |  |

## 10. 

 MXCmacOS CLI  Node/Python  RPC [](./backend-options.md#53-)

 11 

1.  Windows  named pipe  Unix domain socket 
2.  Node  Python  A →  B →  B →  A 
3. 
4. 
5.  ID 
6. Windows  UAC
7.  renderer 

 [API ](./api.md) macOS MXC 

## 11.  demo 

`packages/sandbox``@cherrystudio/sandbox` private2026-10-12  MXC Seatbelt leaseC supervisor RPC CLI  API



```text
packages/sandbox/
  src/
    types.ts                       # SpecProbeCompletionRPC 
    host/
      SandboxManager.ts            #  RPC 
      instance.ts                  # ready/completion
      validateSpec.ts              # 
      ByteQueue.ts                 # 
    backends/
      types.ts                     # SandboxBackendBackendLease
      resolveBackend.ts            #  MXC
      mxc/
        MxcBackend.ts              # 
        policy.ts                  # SandboxSpec  MXC 
        lease.ts                   # SDK 
    rpc/
      peer.ts                      # vscode-jsonrpc 
    cli/
      lab.ts                       #  API 
  examples/
    host.mjs
    rpcHost.mjs
    rpcGuest.mjs
    rpcGuest.py
  tests/
    contracts/                     # 
    acceptance/                    #  CLI 
    rpc.test.ts                    # Node/Python 
```

 macOS CLI  stdio RPCNode  `/rpc` export  MXC Python  SDK`tree: unverified`  MXC 



1.  MXC  Linux  Windows  WSL2 Windows 
2.  API  RPC schema request/handle  [](../../packages/sandbox/README.md) 
3.  Electron 

 Electron Agent  MXC  [](./backend-options.md) CLI 
