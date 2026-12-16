按 [Codex CLI 接入](https://github.com/zyycn/codex-proxy-rs/wiki/Codex-CLI-接入) 复制的配置已启用原生生图。使用静态密钥即可生图，无需开启 WebSocket。想同时[切换 Daybreak](https://github.com/zyycn/codex-proxy-rs/wiki/Codex-CLI-切换-Daybreak) 时，保留生图设置并改用命令认证

## 生成第一张图片

确认当前密钥有生图权限，上游 Codex 账号有可用额度。实际生成图片会消耗额度

1. 在 Codex CLI 中输入 `/model`，选择支持图片输入的对话模型
2. 发送「请用原生生图工具生成一张雪山明信片」
3. 确认 Codex 调用了 `image_gen.imagegen`，检查返回的图片和保存位置

## 检查已有配置

如果手动合并过配置，在 `config.toml` 的对应表中核对以下字段。不要重复创建同名表。使用自定义 Provider 时，把表名中的 `OpenAI` 换成 `model_provider` 的值

```toml
[model_providers.OpenAI]
requires_openai_auth = false

[model_providers.OpenAI.http_headers]
X-OpenAI-Actor-Authorization = "proxy-managed"

[features]
api_key_model_discovery = true
image_generation = true
```

保留已有的网关地址和认证配置。修改后完全退出并重启 Codex

## 常见问题

| 现象 | 检查方法 |
| --- | --- |
| 没有原生生图工具 | 核对模型的图片输入能力、`image_generation`、`requires_openai_auth = false` 和 Actor 请求头。客户端缓存的 Free 登录也可能影响[工具是否显示](https://github.com/openai/codex/blob/1009efd55b938f3e7c7e04d2ca19e4e54b2d389d/codex-rs/core/src/tools/spec_plan.rs#L1060-L1095) |
| 生图工具已调用但请求失败 | 检查 Key 的生图权限、上游账号支持的图片模型和可用额度 |

更多说明见 [CPR 生图和 WebSocket](https://github.com/zyycn/codex-proxy-rs/blob/main/deploy/README.md#生图和-websocket)
