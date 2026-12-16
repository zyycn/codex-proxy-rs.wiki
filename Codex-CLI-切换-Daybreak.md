要在 Codex CLI 中用 `/daybreak` 切换档位，先按 [Codex CLI 接入](https://github.com/zyycn/codex-proxy-rs/wiki/Codex-CLI-接入) 确认能正常对话，再把静态密钥改为命令认证。可以继续使用同一把 Client Key 和[原生生图](https://github.com/zyycn/codex-proxy-rs/wiki/Codex-CLI-原生生图)

先运行 `codex --version`。请使用 [Codex CLI 0.178.0](https://github.com/openai/codex/releases/tag/rust-v0.178.0) 或更新版本，该版本已[支持通过命令认证使用 Daybreak](https://github.com/openai/codex/pull/66721)。账号和模型还需要具备相应权限

## 修改 Provider 配置

完全退出 Codex，备份用户目录中的 `config.toml`，准备好当前的 Client Key。以下示例沿用 CPR 模板里的 `OpenAI`，自定义过 `model_provider` 时请同步替换各表名中的 Provider ID，注意大小写

1. 在 `[model_providers.OpenAI]` 中删除 `experimental_bearer_token`，如果配过 `env_key` 也一并删除。保留 `requires_openai_auth = false`、`base_url` 和 `model_catalog_url`
2. 在已有的 `[model_providers.OpenAI.capabilities]` 中添加或启用 `cyber_access_programs`。保留原来的压缩设置、模型发现和生图相关配置

```toml
[model_providers.OpenAI.capabilities]
remote_compaction = "v2"
cyber_access_programs = true
```

## 选择一种读取密钥的方式

将下列任意一种 `[model_providers.OpenAI.auth]` 配置添加到文件末尾。已有该表时替换其内容。Codex 会运行指定的命令，把标准输出作为密钥。不要把密钥直接写进 `args`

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

## 验证档位切换

在 `/model` 中选择有 Daybreak 资格的模型，输入 `/daybreak`。切换结果从下一轮生效，再次输入可切回标准档

## 常见问题

| 现象 | 检查方法 |
| --- | --- |
| `/daybreak` 仍提示需要登录 | 检查 CLI 版本、实际启用的 Provider 和 `auth.command`。仅设置 `daybreak = true` 无法满足认证条件 |
| 提示获取密钥失败 | 检查认证程序的路径。使用环境变量时，从设置了变量的终端启动。使用文件时，检查绝对路径和读取权限 |
| 目录里没有 Daybreak 档位 | 用同一把 Key 请求 `GET /v1/models?client_version=0.178.0`，查看目标模型的 `available_access_programs.cyber`。直接请求 `/v1/models` 只返回普通列表。使用远程目录时移除 `model_catalog_json` 覆盖 |
| 有模型但无法选择档位 | 让管理员刷新相关账号的模型目录，核对 Key 的分组和该模型实际获准的档位。配置不会授予上游权限 |

更多设置见 [CPR 模型目录](https://github.com/zyycn/codex-proxy-rs/blob/main/docs/api.md#模型目录)和 [Codex 认证命令说明](https://learn.chatgpt.com/docs/config-file/config-advanced)
