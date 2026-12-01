---
name: codex-uscr-routing
description: >-
  Enable or restore the Codex ChatGPT routing header
  x-openai-account-routing-override: us_cr when the selected model is at
  capacity or servers are overloaded. If CC Switch manages Codex, guide the
  user to fill the provider config instead of writing config.toml. Use when
  the user asks to apply, reapply, or revert the us_cr workaround, restore
  official ChatGPT login, mentions CC Switch, or mentions Selected model is
  at capacity.
---

# Codex us_cr 路由

官方 ChatGPT 登录在账号路由为 `NO_CONSTRAINT` 时会清掉 `x-openai-account-routing-override`。请求仍发到 `https://chatgpt.com/backend-api/codex`，额度仍是该 ChatGPT 账号。

不打印 access token、refresh token 或完整 account id。回复里最多带 account id 末四位。

## 先判断 CC Switch

以下任一成立就走「CC Switch」，不要运行 `apply`：

- 用户目录存在 `.cc-switch/cc-switch.db`（Windows：`%USERPROFILE%\.cc-switch\cc-switch.db`）
- 或存在 `.cc-switch/settings.json`

没有这些文件时，走「直接改配置」。

## CC Switch

CC Switch 在保存或切换供应商时重写 `config.toml`。只改磁盘上的文件会被盖掉。引导用户在 CC Switch 的 Codex 供应商配置框里改。

- `settings.json` 里 `unifyCodexSessionHistory` 为 true 时，`model_provider` 固定写回 `"custom"`。不要让用户改成 `uscr`。
- 供应商片段里的 `requires_openai_auth = false` 会被删掉。缺省就是 false。不要要求用户留着这一行，也不要写成 true。写成 true 时桌面端会去掉 `us_cr`。
- 表名必须和保存后磁盘上的 `model_provider` 一致。统一会话历史开启时就是 `[model_providers.custom]`。

代理要做的：

1. 读 `.cc-switch/settings.json`。若 `preserveCodexOfficialAuthOnSwitch` 不是 true，先让用户打开「非接管切换时保留官方登录」。否则一切换，ChatGPT 登录会离开 `auth.json`。
2. 在 `$CODEX_HOME`（默认 `~/.codex`）写入 `uscr_token.py`。不要把令牌写进这个文件以外的地方。Windows 路径用原始字符串。

```python
import json
print(json.load(open(r"<CODEX_HOME>/auth.json", encoding="utf-8"))["tokens"]["access_token"])
```

3. 让用户保留原有全局段（`service_tier`、`model`、`model_reasoning_effort`、desktop、插件、MCP、项目信任）。API Key 留空。供应商片段改成：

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

`ChatGPT-Account-Id` 由用户从 `auth.json` 的 `tokens.account_id` 自己复制。`command` 用 PATH 上的 `python3`，没有则用 `python`。`args` 用正斜杠。

4. 用户说填好后，读 `config.toml` 核对，不要读出令牌：

- `model_provider` 仍是 CC Switch 写回的值（统一历史时为 `custom`）
- 对应的 `[model_providers.<该值>]` 有正确的 `base_url`、`wire_api`、`us_cr` 头
- `ChatGPT-Account-Id` 与 `tokens.account_id` 一致
- `auth.command` 指向脚本，且脚本文件存在
- 没有 `requires_openai_auth = true`
- 没有落在顶层的 `name = "ChatGPT us_cr"`
- 若还留着用不到的 `[model_providers.uscr]`，让用户删掉

5. 让用户在 CC Switch 里保存，完全退出 Codex（含托盘），再新开对话。旧对话仍用创建时的提供方。

不要改 `service_tier`、`model`、`model_reasoning_effort`，除非用户另说。

## 直接改配置

没有 CC Switch 时，在技能目录执行。脚本只改 `$CODEX_HOME`。

```bash
python3 scripts/uscr_routing.py status
python3 scripts/uscr_routing.py apply
python3 scripts/uscr_routing.py restore
python3 scripts/uscr_routing.py restore --purge
```

- `apply`：写入 `uscr_token.py`，把 `model_provider` 设为 `uscr`。不改 `model` 和 `model_reasoning_effort`。
- `restore`：恢复原来的 `model_provider`。
- `restore --purge`：再删除提供方、脚本和状态文件。

改完要完全退出并重启 Codex，然后新开对话。不要把请求头写进 `requires_openai_auth = true` 的提供方。

## 确认是否生效

需要验证时再发一条短请求。只汇报状态类别（完成、overloaded、at capacity、超时），不贴令牌和响应正文。
