# Codex CLI 的 @Chrome 授权连接排障

Desktop 中的 `@Chrome` 可用，但独立 Codex CLI / daemon 提示 `The browser access host is unavailable` 时，应检查 CUA 插件能否取得 Desktop 的授权宿主连接参数

本文依据 Linux 上 Desktop `26.1027.30824`、官方 `unified-computer-use` 插件 `26.1027.30824` 与独立 CLI `0.166.0` 的实际排查和浏览器操作验证，核实日期为 2026-10-31。这里的恢复方式是本地临时兼容配置，不代表其他版本或登录模式均适用

## 故障位置

已确认的直接原因是独立 CLI / daemon 启动的 `cua_repl` 缺少 Desktop 授权宿主的运行时参数

Desktop 将官方 CUA 插件配置写入共享的 Codex 配置目录，独立 CLI 也会加载这个插件。该版本插件的启动脚本会启用浏览器访问授权检查，但 Desktop 注入给自身子进程的连接参数，没有出现在本机独立 CLI / daemon 的插件进程中

因此，插件能够启动，浏览器操作却在连接授权宿主之前失败。仅打开 Desktop，不会自动更新已经运行的独立 CLI / daemon 的进程环境

| 环境变量 | 用途 | 取值来源 |
| --- | --- | --- |
| `BROWSER_USE_ACCESS_PIPE_PATH` | Desktop 授权服务的本地 socket 地址 | 当前运行的 Desktop 实例 |
| `BROWSER_USE_ACCESS_VERIFYING_IDENTITY` | 验证授权响应签名的公钥 | 与 socket 对应的同一 Desktop 实例 |
| `BROWSER_USE_ACCESS_EXECUTOR_ID` | 请求浏览器访问的执行器标识 | 当前 Desktop 版本及实际账号模式对应的执行器协议 |

本机表现与 Desktop 升级相关，定位范围是 Desktop 插件与独立 CLI / daemon 的接入衔接。旧版安装包尚未完成差异比对，不能据此认定某个具体上游提交引入了回归

## 如何区分

先确认 Desktop 正在运行、Chrome 已连接，再检查**实际执行浏览器操作的 `cua_repl` 子进程**是否取得上述参数。仅在终端中设置变量，或确认 `.mcp.json` 已声明 `env_vars`，都不能证明已经运行的插件进程收到了值

| 现象 | 排查方向 |
| --- | --- |
| `The browser access host is unavailable` | 授权宿主的 socket 地址或验证公钥缺失 |
| `Cannot authenticate the browser access response` | 响应签名校验失败，检查连接地址与公钥是否来自同一有效实例 |
| `Codex auth token is unavailable` | 登录凭据来源问题，见[登录目录分离配置](Codex-原生生图与-Computer-Use) |
| 参数齐全但浏览器列表为空 | 继续检查 Desktop 与 Chrome 扩展的实际连接 |

本页对应的宿主连接错误发生在本地授权链路，不能直接归因于 CPR 的 Provider、模型请求或上游账号额度

## 临时恢复

以下流程适用于已确认参数缺失的环境。保留插件原有授权检查，由真实 Desktop 宿主决定是否允许访问

1. 保持 Desktop 运行，备份主目录的 `config.toml`，备份文件仅允许当前用户读取
2. 从**当前启用版本**的 `unified-computer-use/.mcp.json` 取得完整 `cua_repl` 服务器定义，在主配置中创建或合并 `[mcp_servers.cua_repl]` 用户覆盖。保留当前版本的启动命令、`--import` 授权脚本、工具配置、超时和原有环境变量；同名 TOML 表只保留一份
3. 在 `[mcp_servers.cua_repl.env]` 中补齐表中的三个变量。socket 地址与公钥取自当前 Desktop 实例，执行器标识必须匹配当前账号模式。已有的 `CODEX_HOME` 和登录目录配置应按其原用途保留
4. 通过当前 app-server 的 `config/mcpServer/reload` 重载 MCP，使变更后的 `cua_repl` 子进程重新启动。仅调用 `js_reset` 不会重新读取 MCP 启动环境
5. 在独立 CLI 会话中执行 `@Chrome 打开 Google`，确认 Chrome 实际打开 Google 并能读取页面。MCP 启动成功或授权探测成功，都不能代替浏览器操作验收

用户配置会覆盖同名插件服务器定义，因此不能只添加三个环境变量而省略完整的服务器启动配置。安装路径按本机实际值填写，运行中的 socket 地址、公钥和执行器值不应作为其他机器可照抄的模板

### 执行器标识的适用条件

本机验证使用了当前 Desktop 实现的 `api-key` 执行器分支；其允许条件是 Desktop 没有已登录的 ChatGPT 主体，且不处于 Work 模式。执行器标识是协议规定的 JSON 数组字符串，包含当前版本的命名空间与模式标记，不能直接把 `api-key` 当作完整值

Desktop 自身子进程使用的 `native-browser-plugin` 标识还依赖 Desktop 的会话登记，不能直接照搬到独立 CLI 会话。其他登录状态应按实际身份流程获取标识，不能靠改写模式标记放宽授权

此环境已验证真实 Desktop 返回 `allowed: true`、响应签名有效，随后通过当前 CLI 的 `cua_repl` 实际打开 Google。验证没有移除授权脚本或关闭签名检查

## 有效期与回退

socket 地址和验证公钥属于当前 Desktop 进程的运行时状态，Desktop 重启后需要重新获取。该版本 Desktop 的配置同步还会清理用户级 `mcp_servers.cua_repl` 覆盖，因此静态补齐不能恢复“打开 Desktop 后 CLI 自动可用”的长期行为

Desktop 重启、插件更新或账号模式变化后，应重新检查有效配置、进程环境与真实浏览器操作。此处的三个参数只恢复当前连接，自动发现和传递连接信息的问题仍待解决

回退时，仅移除本次补入的字段；若整段 `cua_repl` 用户覆盖都是为本次恢复创建的，则移除该覆盖以恢复插件定义。原先已有的登录目录配置按备份逐项恢复，避免用旧备份覆盖其他同时发生的配置修改，然后重载 MCP

## 核实依据

- 插件包 `unified-computer-use/26.1027.30824/require-browser-access.mjs`：当执行器环境变量未定义时将其设为空字符串，使浏览器访问进入授权检查
- Desktop `26.1027.30824` 随附的 `@oai/browser-desktop/scripts/browser-service.mjs`：`H3` 建立当前会话、轮次的授权检查，`lue` 在连接地址或公钥为空时返回 `The browser access host is unavailable`，并验证宿主返回的签名与允许结果
- 同版本 Desktop 安装包中的授权宿主实现：区分原生会话、API Key 与登录身份对应的执行器，并管理当前实例的 socket、公钥及配置同步
- 运行证据：独立 CLI 缺少参数时失败；重载包含当前实例参数的 CUA 配置后，真实宿主授权与 Chrome 页面操作均成功

这些实现细节来自本机对应版本的官方安装包，函数名和打包路径可能随版本变化。验收覆盖当前运行中的 API Key 模式连接，不覆盖其他登录模式或 Desktop 重启后的自动恢复
