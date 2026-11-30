---
description: Windows  WSL2 
status: draft
date: 2026-09-29
sources:
  - src/main/core/utilityProcess/host/processAdapter.ts
  - src/main/core/utilityProcess/host/electronProcessAdapter.ts
---

# Sandbox Backend Options

 [Sandbox ](./architecture.md)MXC RPC 

 [proposal](./proposal.md) [](./design.md)**2026-10-12 demo  MXC RPC**  macOS  Unix socket [MXC demo](../../packages/sandbox/README.md) demo 

 MXC CLI  Node SDK IP loopback deny Node/Python  `@microsoft/mxc-sdk@1.1.0` `SandboxManager`  MXC  RPC  `vscode-jsonrpc`  Content-Length `tree: unverified` SDK 

2026-09-29  macOS ACL macOS 27  Endpoint Security  2.4  macOS 26.5

 [API ](./api.md#6-)API 

 macOSWindowsLinux 2026-09-25  WSL2 4 Windows 

## 1. 

Cherry  RPC

|  |  |  |
| --- | --- | --- |
| macOS | Seatbelt |  |
| Linux | bubblewrap + namespaces + seccomp |  |
| Windows |  AppContainer |  |

Cherry  RPC helper API/RPC  Agent / Harness 

## 2. 

macOS  Seatbelt Linux  bubblewrapnamespaces  seccomp 



- ****
- **** A  B  OS ACL
- ****DNSIPv6 TCP 
- **RPC ** Unix domain socket  RPC  socket
- **** Linux Windows 

### 2.1 

 Cherry  OS  Cherry [](./design.md#2-) runtimeAccess

|  /  |  |  |  |  |  |
| --- | --- | --- | --- | --- | --- |
| macOS  | KeychainTCC  Mach/XPC  | Seatbelt  disclaim |  Cherry  | Node/Python  | Electron  disclaim Cherry  |
| macOS  | Apple EventsLaunchServices |  |  |  |  |
| macOS  UID  |  task port |  Seatbelt  signalprocess-info*mach-priv-task-port  |  UID  |  UID  task port  |  allow-default  deny  |
| macOS  | IP  DNS resolver socket |  |  RPC  | deny  DNS/RPC  socket |  TCP  DNS  |
| Linux  | D-BusX11/Wayland Unix socket FD | //PID FD  seccomp |  |  I/O  | bubblewrap  D-Bus Cherry  |
| Linux  |  netns io_uring  | PID  |  deny/proxy/unrestricted  IPC |  socket  |  |
| Windows  | DPAPI/COM/DCOMWMI |  AppContainer/LPAC desktop/window stationJob UI  |  |  |  desktop |
| Windows  | named pipe /UNC  | pipe ACL |  pipe  |  UNC/ |  |
|  |  ACL/ | [](./design.md#51-) |  | / |  |
|  | fork | Linux  cgroup v2 |  |  | API  CPU// |

[Electron disclaim](https://www.electronjs.org/docs/latest/api/utility-process)[bubblewrap ](https://github.com/containers/bubblewrap#limitations)[Windows ](https://learn.microsoft.com/en-us/windows/win32/secauthz/restricted-tokens)[Linux cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)



### 2.2 macOS 

2026-09-25  macOS 26.5 arm64 **macOS ** API supervisor  2026-10-12  `pnpm test:sandbox`  MXC  MXC 

|  |  |  |
| --- | --- | --- |
|  | bash/cat/true/curl  C fixturestdin I/O  | Node/Pythonnative modules  |
|  |  deny fixture | ****realpath  nlink  API  |
|  deny |  deny  |  denied / |
|  |  IPv4/IPv6  connectIPv4 UDP Unix socket  | **** DNS Mach port  |
|  |  supervisor  signal/task port  | ****KeychainTCC UID  |
|  | fork/self-posix_spawn host SIGKILLlifetime/ |  supervisor  fork  |
|  |  setsid | ****processCount  1  PID/ kill  |
| ready  |  probe/start probe cleanup  |  probe  |
| RPC  Node/Python |  |  |
|  |  | ****entitlementsElectron  x64  |

`allowed/alias`  `secret`  inode `allowed`  alias  secret nlink //

 fixture stdin **** +  deny +  deny denied  deny 

 Chromium  sandbox extension token allowed  read-write token default-deny  extension  blocked  token  fixture extension “ subpath  token ” [Chromium extension ](https://github.com/chromium/chromium/blob/main/sandbox/mac/seatbelt_extension.h)[](https://github.com/chromium/chromium/blob/main/sandbox/mac/seatbelt_extension.cc) libsandbox  API

 open/link/rename Endpoint Security  [Apple  entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.endpoint-security.client) es_new_client  root  Full Disk AccessmacOS 27  2.4 /ACL  macOS  helper

Apple  [event.h](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/event.h)  NOTE_TRACK/NOTE_CHILD  10.5 [setsid ](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/kern/kern_prot.c) setsid“ fork  kqueue ” macOS  supervisor  PID  waitpid 

 → / → Node/Python  RPC →  backend  unavailable helper  setup-required helper demo  spec probe

### 2.3 sandbox-runtime 

2026-09-25 `@anthropic-ai/sandbox-runtime` 0.0.77 [`ddbeb74711c4097014ef3056791efa83f553116c`](https://github.com/anthropics/sandbox-runtime/tree/ddbeb74711c4097014ef3056791efa83f553116c)

|  /  |  |  Cherry  |
| --- | --- | --- |
|  |  schema |  config/ customConfig POSIX argv  shellenv/cwd  |
| macOS | Seatbelt  read-denied  |  deny  Cherry  runtimeAccess |
| Linux | bwrapnamespacesseccomp helper PID  | seccomp helper allowUnixSockets  Linux FD  |
| Windows | WFPACL restricted token Job |  SID runner ACL  cleanup=complete |
|  | HTTP/SOCKS  |  strictAllowlist DNS  commandId  |
|  |  helper |  Electron  |

[](https://github.com/anthropics/sandbox-runtime/blob/ddbeb74711c4097014ef3056791efa83f553116c/src/sandbox/sandbox-manager.ts)[](https://github.com/anthropics/sandbox-runtime/blob/ddbeb74711c4097014ef3056791efa83f553116c/src/sandbox/sandbox-config.ts)[macOS](https://github.com/anthropics/sandbox-runtime/blob/ddbeb74711c4097014ef3056791efa83f553116c/src/sandbox/macos-sandbox-utils.ts)[Linux](https://github.com/anthropics/sandbox-runtime/blob/ddbeb74711c4097014ef3056791efa83f553116c/src/sandbox/linux-sandbox-utils.ts)[Windows helper](https://github.com/anthropics/sandbox-runtime/tree/ddbeb74711c4097014ef3056791efa83f553116c/vendor/srt-win-src)[](https://github.com/anthropics/sandbox-runtime/blob/ddbeb74711c4097014ef3056791efa83f553116c/src/sandbox/resolved-address-guard.ts)

 deny/carve-outCherry deny  runtimeAccess allowWrite  controller  Windows  SID OS 

#### 

 macOS 26.5 (25F71) arm64Node v24.11.1 `npm ci --ignore-scripts`  `npm run build`  HTTP  **SRT ** 2.2  Cherry backend 

|  |  |  |
| --- | --- | --- |
| work secret  denyRead/denyWrite work  secret/value  |  |  Seatbelt  |
|  secret/value rename  work |  EPERMwork  |  |
| NodePython 20 → double → 41 | 0 |  JSON  Cherry  Content-Length  |
|  Node  detached  work  |  | wrapper  tree=gone Seatbelt |
|  customConfig  allowedDomains  |  updateConfig  |  curl  |

 `.context/srt-research/probe.mjs`  `evidence.json` SRT  Cherry 

 [CI ](https://github.com/anthropics/sandbox-runtime/actions/runs/35592577978) 8  x64/arm64  Docker Bun Linux CI  user namespace/AppArmor Windows CI Linux/Windows  CI 

 Apache-2.0ESM Node >=20.11.0Linux  bwrap/socat Windows  helper[](https://github.com/anthropics/sandbox-runtime/blob/ddbeb74711c4097014ef3056791efa83f553116c/.github/workflows/release.yml) npm provenance  Cherry  helper asarTLS 

**** API/RPC  SRT  Cherry  fork backend 

### 2.4 macOS 

2026-09-29  macOS 26.5 (25F71) arm64Xcode macOS 26.5 SDK ACL  ACL  ES ** backend **

#### ACL

|  |  |  |
| --- | --- | --- |
| secret/value  work/alias  inode secret  UID / deny ACL |  EACCESalias  |  ACL  |
|  value  UID  read/write deny ACL |  EACCES ACL  |  ACL  UID  |
| work  deny ACL |  deny alias  |  ACL  |
|  value  FD deny ACL |  open  FD  pread/pwrite  |  ACL  |
|  fixture  value deny-default Seatbelt  deny  |  open  EPERM FD  |  launcher  profile  |
| deny-default Seatbelt  process-fork fork  setsid waitpid  | setsid  SIGKILL  |  fork  tree=gone |

 UID  ACL  Seatbelt  FD  fixture  Cherry launcher  FD supervisor  FD setup pipe  exec MXC  RPC 

 setsid PID  EOF  launchd job `launchd.plist(5)`  AbandonProcessGroup [Apple launchd ](https://github.com/apple-oss-distributions/launchd/blob/main/man/launchd.plist.5)

 `.context/macos-feasibility/``probe.c``run.py` SHA-256  `evidence.json` `xcrun clang -Wall -Wextra -Werror -Wno-deprecated-declarations` Python  fixture 

#### Endpoint Security 

 [es_new_client](https://developer.apple.com/documentation/endpointsecurity/es_new_client(_:_:))  entitlementroot  Full Disk Access SDK  ESClient.h / ESTypes.h ESMessage.h  deadline Apple  ES handler [Apple ES  deadline ](https://developer.apple.com/videos/play/wwdc2020/10159/)

2026-09-29  Apple  macOS 27.0

- [es_new_descendants_client](https://developer.apple.com/documentation/endpointsecurity/es_new_descendants_client(_:_:)) AUTH/NOTIFY NOTIFY ES entitlement root  TCC
- [es_set_deadline_miss_mode](https://developer.apple.com/documentation/endpointsecurity/es_set_deadline_miss_mode(_:_:))  [FAIL_CLOSED](https://developer.apple.com/documentation/endpointsecurity/es_deadline_miss_mode_fail_closed)AUTH /****

 es_new_client es_new_descendants_clientSDK  27 26.5

ES  Cherry  AUTH_OPEN  FD  mmap  Job NOTIFY_FORK 

#### 

|  |  |  |
| --- | --- | --- |
| Seatbelt  /  extension +  | **** |  setsid  |
| Seatbelt +  ACL  ACL | **** |  inode |
| Seatbelt +  +  ACL | **** |  deny UID  |
| Seatbelt +  ES | **** | entitlementroot/FDA |
| Seatbelt + macOS 27  ES client | **** | /SDK  entitlementAUTH FAIL_CLOSED |

 unavailable

1.  helper  entitlement  client FAIL_CLOSED 
2.  handler AUTH client /host/supervisor 
3. / setsid  tree=gone

 macOS  API/RPC  RPC 

### 2.5 CLI 

 ES  [CLI](../../packages/sandbox/README.md#cli)
CLI  `SandboxManager` API  `SandboxSpec`
 Seatbelt profile

 `CLI /  → SandboxManager → SandboxBackend → `
 SRT  CLI 

`lab probe` `lab run`  `start()` macOS
CLI  `unavailable` / `target: not-started`
Linux/Windows CLI  API 



## 3. Windows 



|  |  |  |
| --- | --- | --- |
|  | NTFS ACLWFP  Job Object  |  |
| AppContainer |  | Node/Pythonnamed pipe  |

Codex elevated  unelevated Codex  Cherry [Codex Windows ](https://learn.chatgpt.com/docs/windows/windows-sandbox)

AppContainer  IPC [ AppContainer ](https://learn.microsoft.com/en-us/windows/win32/secauthz/appcontainer-isolation)

### 3.1 

 UAC“”

|  |  |  |
| --- | --- | --- |
|  |  |  |
|  |  |  |

/ ACL  RPC

Microsoft MXC  host-prep  AppContainer  ACL  Null  AppContainer  Node/Python Windows  UAC [MXC host preparation](https://github.com/microsoft/mxc/blob/main/docs/host-prep.md)

 AppContainer SID  Windows 

## 4. WSL2

2026-09-25  WSL2 WSL2  Windows  Virtual Machine Platform [ WSL ](https://learn.microsoft.com/en-us/windows/wsl/faq#does-wsl-2-use-hyper-v)

 `wsl.exe`  WSL2  Windows  API Windows 

## 5. 

 RPC 

 RPC Windows 

### 5.1 Linux 

 OS/AppArmor bwrap  cgroup 

|  |  |  |
| --- | --- | --- |
|  user namespace  Ubuntu 24.04 LTS |  launcher/bwrap  AppArmor  |  unshare  ready |
| AppImage  |  |  bwrap  |
|  user namespace  cgroup  |  |  setup-required  unavailable |

Ubuntu  user namespace capabilities[Ubuntu 24.04 ](https://documentation.ubuntu.com/release-notes/24.04/#unprivileged-user-namespace-restrictions)

 spec 

### 5.2 

 Cherry CI  Cherry 

|  | macOS | Linux | Windows |  |
| --- | --- | --- | --- | --- |
|  |  |  |  | deny  |
|  |  |  |  | DNSIPv6/ |
|  |  supervisor  |  |  |  |
|  |  |  |  | A/B  |
|  |  |  |  |  |
|  |  API  probe  |  |  | / incomplete  |
|  | /I/O  |  |  |  |
| Node/Python  RPC | SRT  |  |  |  |
|  |  arm64  |  |  | / |

### 5.3 

 **macOS ** API/RPC 

|  |  |  |
| --- | --- | --- |
| 1.  |  |  link/rename/ |
| 2.  | / | fork/execsetsid/ kill  PID  |
| 3.  |  macOS Linux  seccomp Windows  |  |
| 4.  |  API  Node/Python RPC  |  |

“”“”“”“”macOS  ACL probe 

 unavailable
