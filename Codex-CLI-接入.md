使用 CPR 的 Client Key 即可接入 Codex CLI。无需另写 `auth.json`，已有的官方登录文件可以保留

## 复制配置

在 CPR 的「API密钥」列表点「使用密钥」，或在密钥用量页点「配置」。选择 OpenAI，复制配置并保存到当前用户的 `config.toml`

| 系统 | 默认文件 |
| --- | --- |
| macOS、Linux、WSL 内的 CLI | `~/.codex/config.toml` |
| 原生 Windows | `%USERPROFILE%\.codex\config.toml` |

设置过 `CODEX_HOME` 时使用该目录下的 `config.toml`。已有配置先备份，再合并同名字段，避免重复定义 TOML 表。基础配置包含明文密钥，请限制文件访问权限，不要提交到 Git

## 验证连接

完全退出 Codex，在终端运行 `codex`。输入 `/model` 选择当前密钥可用的对话模型，发一条普通消息确认连接

如果看不到预期模型，请确认 `base_url` 和 `model_catalog_url` 分别指向同一网关的 `/v1` 和 `/v1/models`，再核对密钥的模型权限

## 其他用法

- [原生生图](https://github.com/zyycn/codex-proxy-rs/wiki/Codex-CLI-原生生图)可以直接使用上面的静态密钥配置
- 要生成音效、续写音频或查询公共音色，按 [Codex CLI 使用 Sound](https://github.com/zyycn/codex-proxy-rs/wiki/Codex-CLI-使用-Sound) 单独配置 MCP 服务
- 要在同一会话里[切换 Daybreak](https://github.com/zyycn/codex-proxy-rs/wiki/Codex-CLI-切换-Daybreak)，请改用命令认证。仍然使用同一把 Client Key
- 要用脚本读取视频片段或让模型分析画面和声音，见[视频理解调用示例](https://github.com/zyycn/codex-proxy-rs/wiki/视频理解调用示例)

通过 CC Switch 一键导入会重建 Provider。需要保留命令认证或生图设置时，请直接使用 CPR 生成的 `config.toml` 并合并已有配置

完整模板见 [CPR 客户端配置](https://github.com/zyycn/codex-proxy-rs/blob/main/deploy/README.md#configtoml)

管理网关的用户可在 [OpenAI 账号管理](https://github.com/zyycn/codex-proxy-rs/wiki/OpenAI-账号管理) 中了解登录设备和自动用卡设置
