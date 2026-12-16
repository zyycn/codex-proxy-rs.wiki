# 用 Codex CLI 连接 CPR

当账号和模型具备相应权限时，用同一把 CPR Client Key 就能在一个会话中切换 Daybreak、调用原生生图。先用 `codex --version` 查看版本，再选接入方式

| 想做什么 | 选择哪种配置 |
| --- | --- |
| 对话、写代码、原生生图 | **静态密钥**，直接复制配置 |
| 同时用 `/daybreak` 切换档位 | **命令认证**，使用 Codex CLI 0.178.0 或更新版本 |

[Codex CLI 0.178.0](https://github.com/openai/codex/releases/tag/rust-v0.178.0) 增加了[命令认证下的 Daybreak 支持](https://github.com/openai/codex/pull/66721)。CLI 0.177.4 仅设置 `cyber_access_programs = true` 仍会提示需要登录。接入 CPR 无需另写 `auth.json`，也不用把上游账号的登录凭据交给客户端

## 1. 复制配置

在 CPR 的「API密钥」列表点「使用密钥」，或在密钥用量页点「配置」，选择 OpenAI。已有配置先备份，在原有表中合并同名字段，避免重复定义

- **静态密钥**　将生成的内容保存到 `~/.codex/config.toml`，仅允许本人读取。完全退出并重启 Codex，直接跳到第 3 步
- **命令认证**　复制配置到同一文件，再单独复制 Client Key。若页面没有认证方式选项，可按下方示例手动修改静态密钥模板

Windows 默认配置文件为 `%USERPROFILE%\.codex\config.toml`。自定义过 `CODEX_HOME` 时修改该目录的 `config.toml`。下文的命令认证示例适用于 macOS 和 Linux

## 2. 让 Codex 读取密钥

命令认证会在需要时运行指定程序，把标准输出作为访问 CPR 的密钥。从静态密钥切换时，先移除该 Provider 的 `experimental_bearer_token` 和 `env_key`，再从下面两种方式中选择一种

### 方式 A · 从当前终端读取

确认用户配置包含以下内容，把两个示例地址和模型名换成自己的。示例中的 `OpenAI` 是自定义 Provider ID，大小写要与各表名一致

```toml
model_provider = "OpenAI"
model = "gpt-6-luna"

[model_providers.OpenAI]
name = "OpenAI"
base_url = "https://your-cpr.example/v1"
model_catalog_url = "https://your-cpr.example/v1/models"
wire_api = "responses"
requires_openai_auth = false

[model_providers.OpenAI.auth]
command = "/usr/bin/printenv"
args = ["CPR_API_KEY"]

[model_providers.OpenAI.capabilities]
cyber_access_programs = true

[model_providers.OpenAI.http_headers]
X-OpenAI-Actor-Authorization = "proxy-managed"

[features]
api_key_model_discovery = true
image_generation = true
```

在 Bash 或 Zsh 中执行下面这行。出现提示后粘贴 Client Key，按回车，输入不会回显。不要加 `Bearer` 前缀

```sh
printf 'CPR Client Key: ' && read -rs CPR_API_KEY && export CPR_API_KEY && printf '\n'
```

完全退出 Codex，在同一终端执行 `codex`。新终端需要重新设置变量。该终端启动的子进程可能继承密钥，用完后执行 `unset CPR_API_KEY`

### 方式 B · 从本机文件读取

如果希望换终端后直接启动，可把 Client Key 单独存放在仅本人可读的文件中。文件只写一行密钥，权限设为 `600`，不要提交到 Git

将上面示例中的整个 `[model_providers.OpenAI.auth]` 表替换为以下内容。把路径换成本机文件的绝对路径，保留引号，不要使用 `~`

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
| 提示获取密钥失败 | 方式 A 需从设置了变量的终端启动，确认 `/usr/bin/printenv` 存在。方式 B 检查文件绝对路径和读取权限 |
| 目录里没有 Daybreak 档位 | 用同一把 Key 请求 `GET /v1/models?client_version=0.178.0`，查看目标模型的 `available_access_programs.cyber`。直接请求 `/v1/models` 只返回普通列表。使用远程目录时移除 `model_catalog_json` 覆盖 |
| 有模型但无法选择档位 | 让管理员刷新相关账号的模型目录，核对 Key 的分组和该模型实际获准的档位。配置不会授予上游权限 |
| 没有原生生图工具 | 核对模型的图片输入能力、`image_generation`、`requires_openai_auth = false` 和 Actor 请求头。客户端缓存的 Free 登录也可能影响[工具是否显示](https://github.com/openai/codex/blob/1009efd55b938f3e7c7e04d2ca19e4e54b2d389d/codex-rs/core/src/tools/spec_plan.rs#L1060-L1095) |
| 生图工具已调用但请求失败 | 检查 Key 的生图权限、上游账号支持的图片模型和可用额度 |
| 切换 CC Switch 后配置丢失 | 一键导入会重建 Provider。需要保留命令认证和生图设置时，使用上面的 TOML 直连 CPR |

更多设置见 [CPR 部署与客户端接入](https://github.com/zyycn/codex-proxy-rs/blob/main/deploy/README.md#客户端配置)、[模型目录](https://github.com/zyycn/codex-proxy-rs/blob/main/docs/api.md#模型目录)和 [Codex 认证命令说明](https://learn.chatgpt.com/docs/config-file/config-advanced)
