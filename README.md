# GPT_solve_at_capacity

Codex 出现下面两种提示时，用这个项目把请求改送到 `us_cr` 调度：

- `Selected model is at capacity`
- `servers are currently overloaded`

改的只有调度。账号、额度、接口都不变。

## 改完之后，请求变成什么样

Codex 仍然请求 `https://chatgpt.com/backend-api/codex`，仍然使用本机已有的 ChatGPT 登录。多出来的只有请求头：

```http
x-openai-account-routing-override: us_cr
```

因此：

- 扣的是这个 ChatGPT 账号的 Codex 额度，不是 OpenAI API 按量计费。
- 不需要 OpenAI API key，也不会把请求发到 `api.openai.com`。
- 界面会变成「自定义提供方 / API 登录」的样子。这是客户端的接入方式变了，计费账号没有变。
- Fast 模式是另一项设置，`service_tier = "priority"`。本项目不改它。

## 为什么不能只在配置里加这一行

官方 Codex 登录、自定义提供方、CC Switch 会先后把这一行拿掉或盖掉。所以要绕开它们，而不是把请求头写进原来的官方配置。

1. **官方登录会删掉这个头。** 账号检查结果是 `NO_CONSTRAINT` 时，Codex 发现后会清掉 `x-openai-account-routing-override`。写成官方提供方，并且 `requires_openai_auth = true`，这个头到不了服务器。
2. **自定义提供方不会自己登录。** 绕开官方登录后，Codex 不再读取 ChatGPT 登录态，只接受一条外部命令打印出来的令牌。`uscr_token.py` 做的就是这件事：Codex 发请求前运行它，它从 `~/.codex/auth.json` 读出当前 access token 并打印。令牌不写进 `config.toml`。`auth.json` 被挪走时，脚本再去读 CC Switch 的登录备份。
3. **CC Switch 会重写整个 `config.toml`。** 保存或切换供应商时，磁盘上的手改会消失。配置要写在 CC Switch 的供应商框里。它会把提供方名写成 `custom`。切换前要打开「非接管切换时保留官方登录」，否则 `auth.json` 会被挪走，脚本就读不到令牌。

## 先看你用不用 CC Switch

家里有下面任一文件，就用「用了 CC Switch」：

- `~/.cc-switch/cc-switch.db`
- `~/.cc-switch/settings.json`
- Windows：`%USERPROFILE%\.cc-switch\` 下的同名文件

没有这些文件，才用后面的脚本直接改 `~/.codex`。

## 用了 CC Switch

不要运行 `apply`。CC Switch 下次保存会把脚本写进去的内容盖掉。

1. 打开「非接管切换时保留官方登录」。
2. 在 Codex 供应商里新建或编辑一个供应商。API Key 留空。
3. 把原来的全局配置留在配置里，包括 `service_tier`、`model`、插件、MCP、项目信任。供应商部分改成：

```toml
model_provider = "custom"

[model_providers.custom]
name = "ChatGPT us_cr"
base_url = "https://chatgpt.com/backend-api/codex"
wire_api = "responses"

[model_providers.custom.http_headers]
"x-openai-account-routing-override" = "us_cr"
"ChatGPT-Account-Id" = "<auth.json 里的 tokens.account_id>"

[model_providers.custom.auth]
command = "python3"
args = ["<家目录>/.codex/uscr_token.py"]
timeout_ms = 5000
refresh_interval_ms = 0
```

不要写 `requires_openai_auth`。写成 `true` 时，桌面端会删掉 `us_cr`。CC Switch 也会删掉 `false`，缺省就是 `false`。

4. `ChatGPT-Account-Id` 从 `~/.codex/auth.json` 的 `tokens.account_id` 复制。`args` 用正斜杠，指向本机的 `uscr_token.py`。
5. 在 CC Switch 里保存，切换到这个供应商。
6. 完全退出 Codex，包括托盘，再新开一个对话。已经打开的旧对话仍走创建时的提供方。

`uscr_token.py` 可以放成这样。把路径换成自己的 `CODEX_HOME`，默认是 `~/.codex`：

```python
import json
print(json.load(open(r"<CODEX_HOME>/auth.json", encoding="utf-8"))["tokens"]["access_token"])
```

## 没有 CC Switch

需要 Python 3。配置目录默认是 `~/.codex`，可以用环境变量 `CODEX_HOME` 换地方。

```bash
python3 codex-uscr-routing/scripts/uscr_routing.py status
python3 codex-uscr-routing/scripts/uscr_routing.py apply
python3 codex-uscr-routing/scripts/uscr_routing.py restore
python3 codex-uscr-routing/scripts/uscr_routing.py restore --purge
```

- `status`：看现在是官方登录还是已经切到 `uscr`。
- `apply`：写入 `uscr_token.py`，把 `model_provider` 设为 `uscr`。不改当前模型和推理档位。
- `restore`：回到启用前的提供方，`uscr` 定义先留着。
- `restore --purge`：连提供方定义、令牌脚本和状态文件一起删除。

改完后完全退出并重启 Codex，再新开一个对话。

## 给 Agent 的说明

判断 CC Switch、核对保存结果的步骤在 [`codex-uscr-routing/SKILL.md`](codex-uscr-routing/SKILL.md)。

## 贡献者

- [ZHYLAR](https://github.com/ZHYLAR)

## 许可

[MIT](LICENSE)
