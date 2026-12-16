# 用 Codex CLI 连接 CPR

使用 CPR 生成的配置即可对话和写代码。账号、密钥和模型支持生图时，还可以直接调用原生生图工具。需要在同一会话里用 `/daybreak` 切换档位时，再按第 2 步改成命令认证。两种方式都用 CPR Client Key，无需把密钥写入 `auth.json`

## 1. 复制基础配置

在 CPR 的「API密钥」列表点「使用密钥」，或在密钥用量页点「配置」。选择 OpenAI，复制配置并保存到当前用户的 `config.toml`

| 系统 | 默认文件 |
| --- | --- |
| macOS、Linux、WSL 内的 CLI | `~/.codex/config.toml` |
| 原生 Windows | `%USERPROFILE%\.codex\config.toml` |

设置过 `CODEX_HOME` 时使用该目录下的 `config.toml`。已有配置先备份，再合并同名字段，避免重复定义 TOML 表。基础配置包含明文密钥，请限制文件访问权限，不要提交到 Git

如果只需要对话和生图，保留静态密钥，完全退出并重启 Codex，直接跳到第 3 步

## 2. 为 Daybreak 配置命令认证（可选）

先用 `codex --version` 确认版本。[Codex CLI 0.178.0](https://github.com/openai/codex/releases/tag/rust-v0.178.0) 增加了[命令认证下的 Daybreak 支持](https://github.com/openai/codex/pull/66721)。在 0.177.4 中只声明 `cyber_access_programs = true` 仍会提示需要登录

完全退出 Codex，准备好当前的 Client Key。以下示例沿用 CPR 模板里的 `OpenAI`，如果修改过 `model_provider`，请相应替换所有表名中的 Provider ID，注意大小写

1. 在 `[model_providers.OpenAI]` 中删除 `experimental_bearer_token`，如果配过 `env_key` 也一并删除。保留 `requires_openai_auth = false`、`base_url` 和指向同一网关的 `model_catalog_url`
2. 在已有的 `[model_providers.OpenAI.capabilities]` 中启用 `cyber_access_programs`。保留原来的压缩设置，以及模板中的 `api_key_model_discovery = true`、`image_generation = true` 和 `X-OpenAI-Actor-Authorization = "proxy-managed"`
3. 从下面三种方式中选择一种，在配置文件末尾添加对应的 `[model_providers.OpenAI.auth]` 表。已有该表时替换其内容。密钥由命令的标准输出提供，不要把密钥本身写进 `args`

修改后的能力配置如下

```toml
[model_providers.OpenAI.capabilities]
remote_compaction = "v2"
cyber_access_programs = true
```

### macOS / Linux / WSL · 读取环境变量

```toml
[model_providers.OpenAI.auth]
command = "/usr/bin/printenv"
args = ["CPR_API_KEY"]
```

在 Bash 或 Zsh 中执行下面这行，按提示粘贴 Client Key 并回车。输入不会回显，密钥前不要加 `Bearer`

```sh
printf 'CPR Client Key: ' && read -rs CPR_API_KEY && export CPR_API_KEY && printf '\n'
```

在同一终端启动 `codex`，使用完可执行 `unset CPR_API_KEY`

### Windows · 通过 PowerShell 读取环境变量

[Windows 支持命令认证](https://learn.chatgpt.com/docs/enterprise/connect-to-a-gateway#configure-the-windows-app)。以下示例使用 Windows PowerShell 5.1 的默认路径，若安装位置不同请替换。TOML 路径用单引号保留反斜杠

```toml
[model_providers.OpenAI.auth]
command = 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
args = ["-NoProfile", "-NonInteractive", "-Command", "$env:CPR_API_KEY"]
```

在 PowerShell 中执行下面这行，按提示粘贴 Client Key 并回车。[`Read-Host`](https://learn.microsoft.com/zh-cn/powershell/module/microsoft.powershell.utility/read-host?view=powershell-5.1) 会隐藏输入内容，环境变量中保存的是明文

```powershell
$env:CPR_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'CPR Client Key' -AsSecureString)).Password
```

在同一窗口启动 `codex`，使用完可执行 `Remove-Item Env:CPR_API_KEY`

以上两种环境变量方式只对当前终端及其子进程生效，换终端后需要重新设置。不要在共享终端或日志中输出密钥

### macOS / Linux / WSL · 读取本机文件

若希望换终端后直接启动，可把 Client Key 单独存放在仅本人可读的文件中。文件只写一行密钥，权限设为 `600`，不要提交到 Git。把下面的路径换成该文件的绝对路径，不要使用 `~`

```toml
[model_providers.OpenAI.auth]
command = "/bin/cat"
args = ["/absolute/path/to/cpr-key"]
```

保存后重新启动 Codex。此方式不依赖 `CPR_API_KEY`，文件里的密钥仍是明文

## 3. 验证连接

1. 输入 `/model`，选择当前 Key 可用的对话模型，发一条普通消息确认连接
2. 使用命令认证时，选择有 Daybreak 资格的模型，输入 `/daybreak`。切换结果从下一轮生效，再次输入可切回标准档
3. 需要生图时，选择支持图片输入的对话模型，发送「请用原生生图工具生成一张雪山明信片」。成功后检查 Codex 返回的图片和保存位置。真实生图会消耗额度

## 常见问题

| 现象 | 检查方法 |
| --- | --- |
| `/daybreak` 仍提示需要登录 | 检查 CLI 版本、实际启用的 Provider 和 `auth.command`。仅设置 `daybreak = true` 无法满足认证条件 |
| 提示获取密钥失败 | 检查认证程序的路径。使用环境变量时，从设置了变量的终端启动。使用文件时，检查绝对路径和读取权限 |
| 目录里没有 Daybreak 档位 | 用同一把 Key 请求 `GET /v1/models?client_version=0.178.0`，查看目标模型的 `available_access_programs.cyber`。直接请求 `/v1/models` 只返回普通列表。使用远程目录时移除 `model_catalog_json` 覆盖 |
| 有模型但无法选择档位 | 让管理员刷新相关账号的模型目录，核对 Key 的分组和该模型实际获准的档位。配置不会授予上游权限 |
| 没有原生生图工具 | 核对模型的图片输入能力、`image_generation`、`requires_openai_auth = false` 和 Actor 请求头。客户端缓存的 Free 登录也可能影响[工具是否显示](https://github.com/openai/codex/blob/1009efd55b938f3e7c7e04d2ca19e4e54b2d389d/codex-rs/core/src/tools/spec_plan.rs#L1060-L1095) |
| 生图工具已调用但请求失败 | 检查 Key 的生图权限、上游账号支持的图片模型和可用额度 |
| 切换 CC Switch 后配置丢失 | 一键导入会重建 Provider。需要保留命令认证和生图设置时，使用上面的 TOML 直连 CPR |

更多设置见 [CPR 部署与客户端接入](https://github.com/zyycn/codex-proxy-rs/blob/main/deploy/README.md#客户端配置)、[模型目录](https://github.com/zyycn/codex-proxy-rs/blob/main/docs/api.md#模型目录)和 [Codex 认证命令说明](https://learn.chatgpt.com/docs/config-file/config-advanced)
