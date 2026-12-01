# GPT_solve_at_capacity

在 Codex 返回容量错误时，为请求附加调度头 `x-openai-account-routing-override: us_cr`。

适用于以下提示：

- `Selected model is at capacity`
- `servers are currently overloaded`

本仓库是一个 Agent Skill，技能目录为 [`codex-uscr-routing`](codex-uscr-routing/SKILL.md)。将仓库交给 Codex、Cursor 或其他支持 `SKILL.md` 的 Agent 后，由 Agent 读取技能并按当前环境指导操作：判断是否由 CC Switch 管理 Codex，再选择供应商配置或本地脚本。用户按 Agent 给出的步骤执行，不需要自行判断该改哪一层配置。

## 效果

启用后，请求仍发往 `https://chatgpt.com/backend-api/codex`，并继续使用本机 ChatGPT 登录态。新增请求头如下：

```http
x-openai-account-routing-override: us_cr
```

- 用量计入当前 ChatGPT 账号的 Codex 额度。
- 配置中不写入 OpenAI API key，请求也不发往 `api.openai.com`。
- 客户端以自定义提供方接入，界面显示为 API 登录。计费账号保持不变。
- Fast 模式由 `service_tier = "priority"` 控制。本项目不修改该项。

## 原理

官方登录、自定义提供方与 CC Switch 都会覆盖直接写入的请求头，因此需要按下列约束接入。

1. **官方登录会移除该请求头。** 账号路由为 `NO_CONSTRAINT` 时，Codex 在路由发现后删除 `x-openai-account-routing-override`。提供方若为官方登录且 `requires_openai_auth = true`，该请求头不会到达服务端。
2. **自定义提供方通过外部命令取得令牌。** 脱离官方登录后，Codex 不再读取 ChatGPT 登录态，只接受外部命令打印的访问令牌。`uscr_token.py` 在每次请求前执行：从 `~/.codex/auth.json` 读取 access token 并输出到标准输出。令牌不写入 `config.toml`。若 `auth.json` 不存在，脚本再读取 CC Switch 的登录备份。
3. **CC Switch 在保存或切换供应商时重写 `config.toml`。** 仅修改磁盘文件会在下一次保存时丢失。配置应写入 CC Switch 的供应商配置。CC Switch 将提供方名称写为 `custom`。切换前需开启「非接管切换时保留官方登录」，否则 `auth.json` 会被移走，脚本无法读取令牌。

## 使用条件

存在以下任一文件时，按 [CC Switch](#cc-switch) 配置：

- `~/.cc-switch/cc-switch.db`
- `~/.cc-switch/settings.json`
- Windows：`%USERPROFILE%\.cc-switch\` 下的同名文件

上述文件均不存在时，按 [直接修改配置](#直接修改配置) 使用脚本。脚本需要 Python 3。Codex 配置目录默认为 `~/.codex`，可通过环境变量 `CODEX_HOME` 指定。

## CC Switch

使用 CC Switch 时不要执行 `apply`。CC Switch 会在下次保存时覆盖脚本写入的内容。

1. 开启「非接管切换时保留官方登录」。
2. 在 Codex 供应商中新建或编辑供应商。API Key 留空。
3. 保留原有全局配置，包括 `service_tier`、`model`、插件、MCP 与项目信任。供应商片段使用：

```toml
model_provider = "custom"

[model_providers.custom]
name = "ChatGPT us_cr"
base_url = "https://chatgpt.com/backend-api/codex"
wire_api = "responses"

[model_providers.custom.http_headers]
"x-openai-account-routing-override" = "us_cr"
"ChatGPT-Account-Id" = "<tokens.account_id>"

[model_providers.custom.auth]
command = "python3"
args = ["<CODEX_HOME>/uscr_token.py"]
timeout_ms = 5000
refresh_interval_ms = 0
```

配置中不要加入 `requires_openai_auth`。该值为 `true` 时，桌面端会移除 `us_cr`。CC Switch 会删除值为 `false` 的同名项，缺省即为 `false`。

4. `ChatGPT-Account-Id` 取自 `~/.codex/auth.json` 的 `tokens.account_id`。`args` 使用正斜杠，并指向本机 `uscr_token.py`。
5. 在 CC Switch 中保存，并切换到该供应商。
6. 完全退出 Codex（包括托盘进程），然后新建对话。已有对话继续使用创建时的提供方。

令牌脚本默认路径为 `$CODEX_HOME/uscr_token.py`：

```python
import json
print(json.load(open(r"<CODEX_HOME>/auth.json", encoding="utf-8"))["tokens"]["access_token"])
```

## 直接修改配置

```bash
python3 codex-uscr-routing/scripts/uscr_routing.py status
python3 codex-uscr-routing/scripts/uscr_routing.py apply
python3 codex-uscr-routing/scripts/uscr_routing.py restore
python3 codex-uscr-routing/scripts/uscr_routing.py restore --purge
```

| 命令 | 作用 |
| --- | --- |
| `status` | 查看当前提供方是否为 `uscr` |
| `apply` | 写入 `uscr_token.py`，并将 `model_provider` 设为 `uscr`。不修改模型与推理档位 |
| `restore` | 恢复启用前的提供方，保留 `uscr` 定义 |
| `restore --purge` | 同时删除提供方定义、令牌脚本与状态文件 |

修改完成后，完全退出并重新启动 Codex，再新建对话。

## 技能内容

[`codex-uscr-routing/SKILL.md`](codex-uscr-routing/SKILL.md) 供 Agent 执行。其中包含 CC Switch 的判断条件、供应商配置片段、保存后的核对项，以及无 CC Switch 时的脚本命令。Agent 不在回复中输出访问令牌或完整账号 ID。

## 贡献者

- [ZHYLAR](https://github.com/ZHYLAR)

## 许可

[MIT](LICENSE)
