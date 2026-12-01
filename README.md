# GPT_solve_at_capacity

缓解 Codex 的 `Selected model is at capacity` 和 `servers are currently overloaded`。

脚本给本机 Codex 加上请求头 `x-openai-account-routing-override: us_cr`，也可以恢复原来的官方登录。

## 行为

- 使用本机已有的 ChatGPT 登录态，额度仍是这个账号的 Codex 订阅。
- 请求仍发到 `https://chatgpt.com/backend-api/codex`。
- 不读取、不写入 OpenAI API key，也不走 `api.openai.com`。
- 不打印访问令牌或完整账号 ID。

请求本身只多带一个 `us_cr` 头。流程变复杂，是因为三层软件都会拆掉「只加一行请求头」：

1. **官方登录会删掉这个头。** 账号路由为 `NO_CONSTRAINT` 时，Codex 发现该结果后会清掉 `x-openai-account-routing-override`。必须改走自定义提供方，官方登录流程才不会插手。
2. **自定义提供方没有内置登录。** 它只认外部命令打印出来的令牌。`uscr_token.py` 从本机 `auth.json` 读出当前 ChatGPT 令牌交给 Codex，令牌不写进配置文件。
3. **CC Switch 会重写配置。** 直接改 `config.toml` 会在下次保存或切换供应商时被盖掉，所以要写在 CC Switch 的供应商配置里。它还会把提供方名写成 `custom`。没开「非接管切换时保留官方登录」时，切换会把 `auth.json` 挪走。

启用后界面会像 API 登录。这是客户端接入形态，计费账号不变。没有 CC Switch 时，用下面的脚本把提供方写成 `uscr`。有 CC Switch 时不要跑 `apply`，按技能说明填供应商配置。

## 使用

需要 Python 3。Codex 配置目录默认是 `~/.codex`，可用 `CODEX_HOME` 覆盖。

```bash
python3 codex-uscr-routing/scripts/uscr_routing.py status
python3 codex-uscr-routing/scripts/uscr_routing.py apply
python3 codex-uscr-routing/scripts/uscr_routing.py restore
python3 codex-uscr-routing/scripts/uscr_routing.py restore --purge
```

- `apply`：启用。不修改当前模型和推理档位。
- `restore`：恢复启用前的提供方，保留 `uscr` 定义。
- `restore --purge`：同时删除提供方、令牌脚本和状态文件。

改完后完全退出并重启 Codex，再新开一个对话。已经打开的旧对话仍使用创建时的提供方。

Fast 模式对应配置里的 `service_tier = "priority"`。脚本不改这一项。

## 给 Agent 的技能

说明在 [`codex-uscr-routing/SKILL.md`](codex-uscr-routing/SKILL.md)。

## 贡献者

- [ZHYLAR](https://github.com/ZHYLAR)

## 许可

[MIT](LICENSE)
