# Codex 原生生图与 Computer Use

通过 CPR 使用原生生图，同时保留 Codex 桌面端的原生 `@Chrome`，可以让主会话与浏览器插件分别使用自己的配置和登录目录：主会话使用 CPR Key，浏览器插件使用本机真实的 ChatGPT 登录

本文中的 Computer Use 指官方 `unified-computer-use` 插件提供的浏览器能力，配置入口为 `cua_repl`。适用依据为 Codex 0.160.0 / 0.162.0 与 CC Switch 4.0.4；路径示例面向 Linux，其他系统需按实际安装位置调整。这是一种本地兼容配置，升级客户端或插件后需要重新核对

登录目录分离只处理凭据来源。Desktop `26.1027.30824` 与独立 CLI / daemon 组合出现 `The browser access host is unavailable` 时，还需检查授权宿主的运行时连接参数，见[CLI 的 @Chrome 授权连接排障](Codex-CLI-的-Chrome-授权连接排障)

## 准备条件

- Codex 桌面端已安装并启用官方 Computer Use 插件，Chrome 已连接到应用
- 本机有可供浏览器插件使用的真实 ChatGPT 登录
- CPR 上游账号具有生图权限和额度，当前对话模型支持图片输入
- 使用文件形式保存登录凭据；本文不直接适用于只在系统钥匙串中保存登录的环境

CPR 的基础接入与完整 Provider 模板见[客户端配置](https://github.com/zyycn/codex-proxy-rs/blob/main/deploy/README.md#客户端配置)

## 配置结构

| 使用方 | 配置目录 | 认证来源 |
| --- | --- | --- |
| 主会话与原生生图 | `~/.codex` | CPR Provider 的 `experimental_bearer_token` |
| 原生 `@Chrome` 插件 | `~/.codex/browser-auth` | 用户自己的 ChatGPT `auth.json` |

完成后的文件结构：

```text
~/.codex/
├── config.toml
└── browser-auth/
    ├── config.toml
    └── auth.json
```

主目录不再保存 ChatGPT 的 `auth.json`，浏览器插件通过自身的 `CODEX_HOME` 使用 `browser-auth`。系统、终端和 Codex 主进程的 `CODEX_HOME` 保持原样

若主目录不是默认的 `~/.codex`，下文所有路径都应替换为实际目录

## 1. 备份与分离登录

完全退出 Codex 和 CC Switch，备份以下文件到仅自己可读的目录：

- `~/.codex/config.toml`
- `~/.codex/auth.json`
- `~/.cc-switch/settings.json`（使用 CC Switch 时）

创建 `~/.codex/browser-auth`，把现有的 `~/.codex/auth.json` **移动**为 `~/.codex/browser-auth/auth.json`。如果目标位置已经有登录文件，先确认其所属账号并单独备份，避免覆盖

这里迁移的是已有 ChatGPT 登录，不是把 CPR Key 写成 `auth.json`，也不修改登录文件中的账号或套餐信息。只保留一个供运行进程使用的登录文件，避免两个目录同时刷新同一份登录凭据

在 `~/.codex/browser-auth/config.toml` 写入：

```toml
model_provider = "openai"
cli_auth_credentials_store = "file"
```

小写 `openai` 表示 Codex 内置的官方 Provider，该目录不配置 CPR 地址和 CPR Key。Linux/macOS 下将目录权限设为 `700`，其中配置与登录文件设为 `600`

## 2. 配置主会话的生图入口

将以下内容合并到主目录的 `config.toml`，保留自己的模型选择与其他配置。示例中的 `OpenAI` 是自定义 Provider ID；若 CC Switch 使用 `custom`，应同时调整 `model_provider` 和所有对应表名

```toml
model_provider = "OpenAI"
cli_auth_credentials_store = "file"

[model_providers.OpenAI]
name = "OpenAI"
base_url = "https://your-cpr.example/v1"
wire_api = "responses"
requires_openai_auth = false
experimental_bearer_token = "<CPR Key>"

[model_providers.OpenAI.http_headers]
X-OpenAI-Actor-Authorization = "proxy-managed"

[features]
image_generation = true
```

`base_url` 和 Key 以 CPR 管理端生成的配置为准，不要直接使用示例值。同名 TOML 表需原地合并，不能重复追加

`proxy-managed` 是 CPR 模板中的 Actor 标记，不是 ChatGPT 登录令牌，也不授予上游生图权限。实际请求仍由 CPR Key 认证，能否生成图片取决于上游账号与服务支持

这一路径要求主目录不加载本地 Free 登录。仅把 `requires_openai_auth` 改成 `false`，但仍保留主目录的 Free 登录，可能仍然看不到原生生图工具

## 3. 为原生浏览器插件指定目录

在主目录的 `config.toml` 中添加完整的 `[mcp_servers.cua_repl]` 配置，内容取自**当前启用版本**的官方插件 `.mcp.json`，只把其 `env.CODEX_HOME` 改为 `browser-auth` 的绝对路径

Linux 默认安装的插件清单位置形如：

```text
~/.codex/plugins/cache/openai-bundled/unified-computer-use/<当前启用版本>/.mcp.json
```

同名用户配置会覆盖插件服务器定义，因此不能只写一个 `[mcp_servers.cua_repl.env]` 表。需要保留插件实际使用的启动命令、参数、工具列表、超时和环境变量，不能把其他机器的安装路径直接复制过来

下面的 Python 3.11+ 命令读取指定清单，生成可合并的 TOML 片段。它只输出片段，不修改配置或登录文件。将命令中的清单路径替换为实际启用版本；如使用自定义主目录，同时修改脚本中的 `browser_home`

```bash
python3 - '/absolute/path/to/unified-computer-use/.mcp.json' <<'PY'
import json
import sys
import tomllib
from pathlib import Path

manifest = json.loads(Path(sys.argv[1]).read_text())
server = dict(manifest["mcpServers"]["cua_repl"])
browser_home = (Path.home() / ".codex" / "browser-auth").resolve()

# 用户 MCP 配置使用服务器字段，不复制插件专用的工具元数据
server.pop("tools", None)
env = dict(server.pop("env", {}))
env["CODEX_HOME"] = str(browser_home)

def value(item):
    if isinstance(item, (str, bool, int, float)):
        return json.dumps(item, ensure_ascii=False, allow_nan=False)
    if isinstance(item, list):
        return "[" + ", ".join(value(part) for part in item) + "]"
    raise TypeError("清单包含需按当前 Codex 配置格式手动转换的字段")

lines = ["[mcp_servers.cua_repl]"]
lines += [f"{json.dumps(k)} = {value(v)}" for k, v in server.items()]
lines += ["", "[mcp_servers.cua_repl.env]"]
lines += [f"{json.dumps(k)} = {value(v)}" for k, v in env.items()]
snippet = "\n".join(lines) + "\n"
tomllib.loads(snippet)
print(snippet, end="")
PY
```

把输出合并到主目录 `config.toml`。如果已有 `cua_repl` 用户配置，先备份，再按清单更新整个服务器段及其 `env` 子表，避免重复定义。生成后的关键区别是：

```toml
[mcp_servers.cua_repl.env]
CODEX_HOME = "/absolute/path/to/.codex/browser-auth"
# 同一表中还应保留从插件清单复制的其他环境变量
```

此处只改变浏览器插件子进程的登录来源。主会话继续读取原来的 CPR Provider 配置

## 4. 配合 CC Switch 使用

在 CC Switch 4.0.4 的「设置 → 应用配置 → Codex」中关闭「非接管切换时保留官方登录」，对应设置为：

```json
{
  "preserveCodexOfficialAuthOnSwitch": false
}
```

如果直接编辑 `~/.cc-switch/settings.json`，应先退出 CC Switch，只合并这个字段，保留其他设置

CC Switch 的 Provider 一键导入不能完成上述整个流程：4.0.4 从导入配置中提取连接字段并重建 Provider，不会完整保留 Actor 请求头、功能开关与 MCP 配置，也不会迁移浏览器登录目录

导入或切换后，应在实际生效的 Provider 配置中保留 `requires_openai_auth = false`、CPR Key 和 Actor 请求头，并保留全局 `image_generation` 与完整 `cua_repl` 配置。通过 CC Switch 管理 Provider 时，把 Provider 相关字段同步保存到其编辑器，避免后续切换覆盖手工修改

本文针对直连 CPR 的配置，不覆盖 CC Switch 本地代理接管模式。切回官方 Provider 可能重新向主目录写入官方登录；再次使用此配置时，需要重新确认主目录的登录状态

## 使用与维护

完全退出并重启 Codex，开启新会话。需要浏览器操作时使用原生 `@Chrome`，需要图片时调用原生生图，例如：

```text
@Chrome 打开 Google
$imagegen 生成一张夏日海滩图片
```

浏览器登录过期时，应在 `browser-auth` 目录对应的环境中重新登录。使用官方 Codex CLI 时可将环境变量限制在这一条命令：

```bash
CODEX_HOME="$HOME/.codex/browser-auth" codex login
```

不要将这个值写成全局环境变量。插件升级后，按新的 `.mcp.json` 更新用户覆盖配置，并保留 `browser-auth` 的路径，防止旧启动路径或环境参数失效

| 现象 | 检查位置 |
| --- | --- |
| 主目录找不到 `auth.json` | 查看 `browser-auth/auth.json`，本方案会迁移登录文件 |
| 原生生图工具未出现 | 主目录是否仍加载 Free 登录、实际 Provider 是否有 Actor 标记与 `requires_openai_auth = false`、功能开关及模型图片输入能力 |
| 生图已发起但失败 | CPR 上游的生图权限、额度与请求错误 |
| 浏览器提示 `Codex auth token is unavailable` | 插件的 `CODEX_HOME`、子目录内置 `openai` 配置、登录是否有效 |
| 浏览器提示 `The browser access host is unavailable` | Desktop 授权宿主连接参数是否传入实际插件进程，见[授权连接排障](Codex-CLI-的-Chrome-授权连接排障) |
| `cua_repl` 无法启动 | 是否复制了完整服务器定义、安装路径和当前插件版本是否匹配 |
| 浏览器列表为空 | Chrome 是否已连接到 Codex，不能仅凭 MCP 启动成功判断浏览器已连接 |

## 恢复为单目录登录

完全退出 Codex 与 CC Switch，先备份当前配置和两个目录中的登录文件。将 `browser-auth/auth.json` 中**最新有效的登录**移回主目录，遇到主目录已有登录时先确认账号，避免覆盖

从主配置中移除本方案的 `cua_repl` 用户覆盖，让官方插件恢复自身定义；按备份恢复或合并 Provider 配置及 CC Switch 的登录保留选项。如果应用配置后又有其他修改，应逐项合并，不要直接覆盖整份文件

登录凭据可能已经自动刷新，优先使用当前有效文件，旧备份不保证仍可使用。恢复后完全重启 Codex；本地 Free 登录与生图工具展示之间的原有约束也会重新适用

## 行为依据

Codex 0.162.0 会先检查本地登录的 Free 套餐，再判断 Provider 是否支持生图；Actor 模式要求 `requires_openai_auth = false` 且存在非空的 `X-OpenAI-Actor-Authorization`。同一版本的 `getAuthStatus` 在 Provider 不要求 OpenAI 登录时不返回登录令牌，因此浏览器插件需要独立的官方登录配置

- [Codex 生图工具可用性判断](https://github.com/openai/codex/blob/c1382380de69521303b416720a52f42d51af6248/codex-rs/core/src/tools/spec_plan.rs#L772-L807)
- [Codex Actor 模式识别](https://github.com/openai/codex/blob/c1382380de69521303b416720a52f42d51af6248/codex-rs/model-provider-info/src/lib.rs#L629-L637)
- [Codex getAuthStatus 登录令牌返回条件](https://github.com/openai/codex/blob/c1382380de69521303b416720a52f42d51af6248/codex-rs/app-server/src/request_processors/account_processor.rs#L1116-L1187)
- [CC Switch 4.0.4 Provider 导入配置构建](https://github.com/farion1231/cc-switch/blob/a29a4f3868e9c6ffc2212957cfa66a718642e344/src-tauri/src/deeplink/provider.rs#L398-L460)与[字段提取](https://github.com/farion1231/cc-switch/blob/a29a4f3868e9c6ffc2212957cfa66a718642e344/src-tauri/src/deeplink/provider.rs#L743-L794)

分离目录仅用于让每个组件读取相应凭据，不改变任何账号的套餐、权限或上游额度
