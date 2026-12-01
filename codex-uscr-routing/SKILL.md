---
name: codex-uscr-routing
description: >-
  Enable or restore the Codex ChatGPT routing header
  x-openai-account-routing-override: us_cr when the selected model is at
  capacity or servers are overloaded. Use when the user asks to apply, reapply,
  or revert the us_cr workaround, restore official ChatGPT login in the Codex
  app, or mentions Selected model is at capacity.
---

# Codex us_cr 路由

官方 ChatGPT 登录在账号路由为 `NO_CONSTRAINT` 时会清掉 `x-openai-account-routing-override`。要让这个头留下来，必须走自定义提供方 `uscr`：同一个 ChatGPT 登录态，请求仍发到 `https://chatgpt.com/backend-api/codex`。额度还是该 ChatGPT 账号，不是 `api.openai.com`。

启用后界面会像 API 登录。这是客户端接入形态，不是换了计费账号。

## 命令

在技能目录执行。脚本只改 `$CODEX_HOME`（默认 `~/.codex`），不打印令牌或完整账号 ID。

```bash
python3 scripts/uscr_routing.py status
python3 scripts/uscr_routing.py apply
python3 scripts/uscr_routing.py restore
python3 scripts/uscr_routing.py restore --purge
```

- `apply`：写入 `uscr_token.py`，把 `model_provider` 设为 `uscr`，刷新提供方配置。不改 `model` 和 `model_reasoning_effort`。第一次启用时记下原来的 `model_provider`。
- `restore`：按记录恢复原来的 `model_provider`（原来没有就删掉这一行）。保留提供方定义，方便再启用。
- `restore --purge`：再删除提供方、`uscr_token.py`、`uscr.config.toml` 和状态文件。

改完要完全退出并重启 Codex，然后新开对话。旧对话仍用创建时的提供方。

## 启用时不要做的事

- 不要把请求头写进内置 ChatGPT 提供方。`requires_openai_auth = true` 时，桌面端发现路由后会删掉 `us_cr`。
- 不要把 access token 写进配置或回复。
- 不要改 `service_tier`、`model`、`model_reasoning_effort`，除非用户另说。

## 确认是否生效

需要验证时再发一条短请求。本机系统代理不会自动进 Python；环境变量为空时，用 `scutil --proxy` 的 HTTP/HTTPS 代理导出 `https_proxy` 后再请求。

官方客户端：

```bash
CODEX_BIN="${CODEX_BIN:-/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex}"
"$CODEX_BIN" exec --ephemeral --skip-git-repo-check --ignore-rules --color never \
  -C /tmp -s read-only -m gpt-6.2-sol -c 'model_reasoning_effort="low"' \
  'Reply with exactly ok'
```

直接对照接口是 `POST /backend-api/codex/responses`，一组不带头，一组带头 `x-openai-account-routing-override: us_cr`。只汇报状态类别（完成、overloaded、at capacity、超时），不贴令牌和响应正文。
