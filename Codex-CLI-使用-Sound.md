先按 [Codex CLI 接入](https://github.com/zyycn/codex-proxy-rs/wiki/Codex-CLI-接入) 确认可以对话，再为 Sound 添加 MCP 服务。请确认你的 Client Key 可以使用已开通 Sound 的 OpenAI 付费 OAuth 账号，实际权限和额度由上游决定

## 1. 添加 MCP 服务

在同一份 `config.toml` 末尾加入以下配置。已有 `[mcp_servers.cpr]` 时合并到原表

```toml
[mcp_servers.cpr]
url = "http://127.0.0.1:8080/v1/openai/backend-api/ps/mcp"
bearer_token_env_var = "CPR_KEY"
tool_timeout_sec = 300
```

把示例地址换成自己的网关地址。若模型的 `base_url` 是 `https://cpr.example.com/v1`，这里就填 `https://cpr.example.com/v1/openai/backend-api/ps/mcp`。远程接入使用 HTTPS

## 2. 在启动 Codex 的终端设置密钥

按提示输入 CPR 的 Client Key，只填密钥本身，省略 `Bearer` 前缀。即使模型已配置静态密钥，MCP 服务仍会单独读取 `CPR_KEY`

**macOS、Linux 或 WSL 中的 Bash / Zsh**

```bash
printf 'CPR Client Key: '
read -r -s CPR_KEY
printf '\n'
export CPR_KEY
codex
```

**Windows PowerShell**

```powershell
$key = Read-Host 'CPR Client Key' -AsSecureString
$env:CPR_KEY = [System.Net.NetworkCredential]::new('', $key).Password
codex
```

这些命令只在当前终端设置密钥。换终端后需重新设置。请勿把密钥粘贴到对话中

## 3. 先查音色，再按需生成

在 Codex 中输入 `/mcp`，展开 `cpr` 查看可用工具。先试下面这句，确认能读到公共音色

> 用 cpr 的 Sound 查询公共音色，参数只传 `{"source":"voicecaster"}`。列出前三个音色的名称和 ID，不生成音频。

**生成和续写会消耗上游额度，内容可能保存在上游账号历史中。** 确认后可以试一次短音效

> 用 cpr 的 Sound 生成 1 秒轻雨敲窗的声音，只提交一次。如果任务还在处理，用原任务 ID 查结果。完成后保存 WAV 和配套的 .dat 文件，只告诉我保存位置和任务 ID，不要贴下载链接。

WAV 用于播放，`.dat` 用于续写。若只返回任务 ID，请让 Codex 用同一把 Client Key 查询原任务。若只看到资源链接，请确认文件已下载到本地

自行处理 MCP 回执时，在 `result.content` 中找到两个 `resource_link`，分别从 `_meta["openai/downloadUrl"]` 获取下载地址。链接含临时授权，请及时保存文件，避免把链接贴进工单或聊天记录

## 工具和限制

| 想做什么 | 网关工具 | 使用条件 |
| --- | --- | --- |
| 生成音频 | `sound.generate_audio` | 提供描述和时长 |
| 查询进度或取回结果 | `sound.get_audio_result` | 使用原 Client Key 和 `task_id` |
| 续写 | `sound.extend_audio` | 已上传并确认的 `source_state` 和公共 `voice_id` 二选一 |
| 列出公共音色 | `sound.list_voices` | 只传 `{"source":"voicecaster"}`，在返回结果中筛选 |
| 查询单个公共音色 | `sound.get_voice` | 使用公共目录中的 `voice_id` |

CPR 只开放表中的 Sound 工具。生成历史、私人音色库和创建音色均未开放

使用本地 `.dat` 续写时，需先按 [Sound 文件上传与结果读取](https://github.com/zyycn/codex-proxy-rs/blob/main/docs/api.md#sound-声音生成) 取得文件引用，不能直接传本地路径。拼接前先看回执说明，部分结果只包含新增片段

## 常见问题

| 现象 | 检查方法 |
| --- | --- |
| 对话正常，`/mcp` 中没有 `cpr` | 核对当前 `CODEX_HOME` 下的配置、MCP 地址和启动终端的 `CPR_KEY`，完全退出后重启 Codex |
| 只看到视频工具 | 请管理员核对该 Key 可用的 OAuth 账号及套餐。Free、套餐缺失或未识别时只展示视频工具，上游 API Key 账号无法使用 Sound |
| `invalid_sound_request` | 列音色时去掉分页参数。续写时只选一种输入 |
| `sound_voice_unavailable` | 重新查询公共目录，使用其中的音色 ID |
| `sound_task_unavailable` | 核对创建任务时的 Client Key 和任务 ID。任务固定在原 OAuth 账号，归属记录按[会话亲和时长](https://github.com/zyycn/codex-proxy-rs/blob/main/docs/api.md#账号亲和与换号)保留，过期后无法凭 ID 找回 |

会话亲和时长与下载链接的有效期相互独立。下载链接失效时，可在任务仍可访问时先查原任务，避免重复生成
