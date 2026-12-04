---
description:  proposal Agent 
status: proposal
date: 2026-09-25
sources:
  - src/main/ai/runtime/pi/PiRuntimeConnection.ts
  - src/main/ai/runtime/pi/approvalExtension.ts
  - src/main/ai/runtime/claudeCode/ClaudeCodeProcessManager.ts
  - src/main/ai/runtime/claudeCode/settingsBuilder.ts
  - src/main/core/utilityProcess/README.md
  - src/main/ai/tools/codeMode/runtime.ts
---

# Sandbox Proposal

 [Sandbox ](./architecture.md)MXC RPC 

 MXC demo2026-10-12  RPC CLI  MXC macOS Windows/Linux  Electron  [ README](../../packages/sandbox/README.md) 

[](./design.md) proposal 

[API ](./api.md) RPC [](../../packages/sandbox/README.md)

2026-09-25  sandbox-runtime  macOS [](./backend-options.md#23-sandbox-runtime-)Cherry 

## 1. 

 SuperAgent  Agent  Extension Host  macOS Windows  Linux WSL2  Linux  Windows 



|  |  |  |
| --- | --- | --- |
| Agent |  |  |
| Extension Host |  |  |

 main 

 Agent 

 API UI  sandbox`defineAgent()``defineWorkflow()`Durable API  Agent  workflow 

## 2. 

 API 



- 
- 
- 
-  CPU
-  `cwd`Worker  OS 

 RPC  Cherry [](./backend-options.md#21-)

 RPC OS  Agent  UI 



## 3. Agent / Harness 

 Cherry 

|  |  |  Cherry  |
| --- | --- | --- |
| Claude Code / Agent SDK |  sandbox  macOS SeatbeltLinux/WSL2 bubblewrap Windows |  SDK MCP [](https://code.claude.com/docs/en/sandboxing) |
| Codex | macOS SeatbeltLinux  bwrap + seccomp Windows  elevated  unelevated  |  Windows [](https://learn.chatgpt.com/docs/agent-approvals-security)[Windows](https://learn.chatgpt.com/docs/windows/windows-sandbox) |
| DeepSeek HarnessDSH |  sandbox contractpolicylocal backendLinux bwrap / LandlockmacOS SeatbeltWindows restricted token + ACL | Windows [](https://github.com/deepseek-ai/deepseek-harness/blob/main/packages/sandbox/README.md)[Windows ](https://github.com/deepseek-ai/deepseek-harness/blob/main/packages/sandbox/sandbox-windows-acl/README.md) |
| Gemini CLI | macOS SeatbeltDocker/PodmanWindows Native Linux gVisor/LXC CLI  | Windows Low integrity [](https://geminicli.com/docs/cli/sandbox/) |
| Pi |  | [](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/security.md) |
| OpenCode |  allow / ask / deny |  OS [](https://opencode.ai/docs/permissions/) |
| OpenClaw | Gateway  DockerPodmanSSH  session / agent  | [](https://docs.openclaw.ai/gateway/sandboxing) |
| LangChain Deep Agents | Sandbox backend  | [](https://docs.langchain.com/oss/python/deepagents/sandboxes) |

VS Code  Extension Host  VS Code [](https://code.visualstudio.com/docs/configure/extensions/extension-runtime-security)

## 4. 

|  |  |  |
| --- | --- | --- |
|  [DSH composition](https://github.com/DrOlu/SuperAgent/blob/4454c4d2e0c948c773b13471036ca58e34f8f21b/src/main/ai/runtime/dsh/compositionBuilder.ts) |  `workspace-write``bypassPermissions`  `danger-full-access` Bash / PowerShell sandbox |  shell  DSH  |
|  [Pi session](../../src/main/ai/runtime/piDurable/PiDurableRuntimeDriver.ts)legacy `pi`  |  SDK  sessionBash spawn hook  |  Bash  Pi  |
|  [Pi approval](https://github.com/DrOlu/SuperAgent/blob/6f6a70d69390637de1cf9e84fd3761700f2f01ed/src/main/ai/runtime/pi/approvalExtension.ts) |  sandboxBash  |  |
| [Claude ](../../src/main/ai/runtime/claudeCode/ClaudeCodeProcessManager.ts)[](../../src/main/ai/runtime/claudeCode/settingsBuilder.ts) |  Cherry  sandbox  |  SDK  sandbox  |
| [Utility Process](../../src/main/core/utilityProcess/README.md) |  sandbox |  utility process  |
| [Code Mode](../../src/main/ai/tools/codeMode/runtime.ts) | Worker  sandbox |  |

 DSH `0.1.2-rc.1` Windows  `partial`DSH  DSH  checkout  Extension Host 

## 5. 

```mermaid
flowchart TB
    AGENT[Agent ] --> SESSION[Sandbox ]
    OWNER[] --> SESSION
    SESSION --> BACKEND[]
    BACKEND --> PROCESS[ Extension Host]
    PROCESS --> RPC[ RPC]
    RPC --> AUTH[]
    AUTH --> API[Cherry ]
```

### 5.1 

- “” sandbox
- “”
- “”
- Harness adapter 

 sandbox Agent 

### 5.2 

 TypeScript 

 `exec(command)`Extension Host Agent  owner 

 RPC 

### 5.3 

|  |  |
| --- | --- |
|  |  |
|  | DNSIPv6 |
|  IPC |  Unix socketWindows named pipe |
|  |  Cherry  API  |
|  |  |
|  |  CPU /  /  |

 spec “”“”“”“” ready

### 5.4 

 ** RPC over  IPC**RPC IPC  macOS / Linux  Unix domain socket  Windows  named pipeJSON-RPC [](./design.md#61-) IpcApi durable 

“ Python”“Python ” API  Node/Python  SDK[](./design.md#64-)

|  |  |  |
| --- | --- | --- |
|  →  |  |  |
|  →  |  |  |





- 
- 
-  IPC 
- 

## 6. 



 RPC 

-  ID
- 
-  shell IPC 
-  API 
- 

[](./design.md#21-)

 RPC  OS RPC  ID ACL IPC 

## 7. 

Cherry DSH  policy / backend  Codex 

[](./backend-options.md) macOS SeatbeltLinux bubblewrap / namespaces / seccomp  Windows AppContainer WSL2 RPC  `packages/sandbox` [ demo](./design.md#11--demo-)



1. Windows  UAC 
2. CPU  Linux 
3. Extension Host  Node 
4. 
5. 
6. Pi  Claude / DSH  sandbox  MCPhooks 
7. 

## 8. 



|  |  |  |
| --- | --- | --- |
|  | macOS  |  unavailable[](./backend-options.md#53-) |
|  |  Node  |  |
|  |  |  API |
|  |  |  |
|  |  Agent  harness |  |

|  |  |
| --- | --- |
|  |  |
|  |  |
|  |  |
| Node / Python  |  shell  |
|  Windows  |  |
|  / LAN / IPv6 / DNS | DNS  |
|  |  |
|  RPC |  |
|  |  preload  |
| ACL  |  |
|  Agent  |  |
|  |  |
|  Windows ACL /  |  |
|  |  |

 Cherry macOS  API  Node/Python  RPC Linux/Windows [](./backend-options.md#52-)
