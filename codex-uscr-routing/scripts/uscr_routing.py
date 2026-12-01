#!/usr/bin/env python3
"""Enable or restore the Codex us_cr routing provider."""

import argparse
import json
import os
import sys
from pathlib import Path

BEGIN = "# BEGIN codex-uscr-routing"
END = "# END codex-uscr-routing"
PROVIDER = "uscr"


def codex_home() -> Path:
    return Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")).expanduser()


def account_id(home: Path) -> str:
    auth_path = home / "auth.json"
    try:
        auth = json.loads(auth_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"missing {auth_path}")
    except json.JSONDecodeError as exc:
        sys.exit(f"invalid auth.json: {exc}")
    token = (auth.get("tokens") or {}).get("account_id")
    if not token or not isinstance(token, str):
        sys.exit("auth.json has no tokens.account_id")
    return token


def read_provider(text: str):
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("model_provider") and "=" in stripped:
            value = stripped.split("=", 1)[1].strip().strip('"').strip("'")
            return value
    return None


def set_provider(text: str, value):
    lines = text.splitlines(keepends=True)
    found = False
    out = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("model_provider") and "=" in stripped:
            found = True
            if value is None:
                continue
            newline = "\n" if line.endswith("\n") else ""
            out.append(f'model_provider = "{value}"{newline}')
        else:
            out.append(line)
    if value is not None and not found:
        insert_at = 0
        for index, line in enumerate(out):
            if line.strip().startswith("service_tier"):
                insert_at = index + 1
                break
        out.insert(insert_at, f'model_provider = "{value}"\n')
    return "".join(out)


def strip_unmarked(text: str) -> str:
    lines = text.splitlines(keepends=True)
    out = []
    skipping = False
    for line in lines:
        stripped = line.strip()
        if not skipping and stripped == "[model_providers.uscr]":
            skipping = True
            continue
        if skipping:
            if stripped == END or (
                stripped.startswith("[") and not stripped.startswith("[model_providers.uscr")
            ):
                skipping = False
                if stripped != END:
                    out.append(line)
            continue
        out.append(line)
    return "".join(out)


def strip_marked(text: str) -> str:
    if BEGIN not in text or END not in text:
        return text
    pre, rest = text.split(BEGIN, 1)
    _, post = rest.split(END, 1)
    if post.startswith("\n"):
        post = post[1:]
    return pre + post


def render_block(home: Path, account: str) -> str:
    token_script = str(home / "uscr_token.py")
    return (
        f"{BEGIN}\n"
        "[model_providers.uscr]\n"
        'name = "ChatGPT us_cr"\n'
        'base_url = "https://chatgpt.com/backend-api/codex"\n'
        'wire_api = "responses"\n'
        "requires_openai_auth = false\n"
        "\n"
        "[model_providers.uscr.http_headers]\n"
        '"x-openai-account-routing-override" = "us_cr"\n'
        f'"ChatGPT-Account-Id" = "{account}"\n'
        "\n"
        "[model_providers.uscr.auth]\n"
        'command = "python3"\n'
        f'args = ["{token_script}"]\n'
        "timeout_ms = 5000\n"
        "refresh_interval_ms = 0\n"
        f"{END}\n"
    )


def write_token_script(home: Path) -> None:
    path = home / "uscr_token.py"
    path.write_text(
        "import json\n"
        f"print(json.load(open({str(home / 'auth.json')!r}))['tokens']['access_token'])\n",
        encoding="utf-8",
    )
    path.chmod(0o700)


def write_profile(home: Path, account: str) -> None:
    body = 'model_provider = "uscr"\n\n' + render_block(home, account)
    (home / "uscr.config.toml").write_text(body, encoding="utf-8")


def load_state(path: Path):
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def suffix(account: str) -> str:
    return account[-4:]


def status(home: Path) -> None:
    config = home / "config.toml"
    text = config.read_text(encoding="utf-8") if config.exists() else ""
    current = read_provider(text)
    state = load_state(home / "uscr-routing-state.json")
    previous = None if state is None else state.get("previous_model_provider")
    print(f"mode={'enabled' if current == PROVIDER else 'official'}")
    print(f"model_provider={current or '<unset>'}")
    print(f"saved_previous={previous if previous else '<unset>'}")
    print(f"provider_block={BEGIN in text}")
    print(f"token_script={(home / 'uscr_token.py').exists()}")
    auth_path = home / "auth.json"
    if auth_path.exists():
        try:
            print(f"account_id_suffix={suffix(account_id(home))}")
        except SystemExit as exc:
            print(f"account_id_suffix=unavailable ({exc})")


def apply(home: Path) -> None:
    home.mkdir(parents=True, exist_ok=True)
    account = account_id(home)
    config_path = home / "config.toml"
    text = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
    state_path = home / "uscr-routing-state.json"
    if not state_path.exists():
        current = read_provider(text)
        previous = None if current in (None, PROVIDER) else current
        state_path.write_text(
            json.dumps({"previous_model_provider": previous}, indent=2) + "\n",
            encoding="utf-8",
        )
    write_token_script(home)
    write_profile(home, account)
    text = set_provider(strip_unmarked(strip_marked(text)), PROVIDER)
    if text and not text.endswith("\n"):
        text += "\n"
    text = text.rstrip() + "\n\n" + render_block(home, account)
    config_path.write_text(text, encoding="utf-8")
    print(f"enabled account_id_suffix={suffix(account)}")


def restore(home: Path, purge: bool) -> None:
    config_path = home / "config.toml"
    text = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
    state = load_state(home / "uscr-routing-state.json") or {}
    previous = state.get("previous_model_provider")
    if read_provider(text) == PROVIDER or previous is not None:
        text = set_provider(text, previous)
    if purge:
        text = strip_unmarked(strip_marked(text))
        for name in ("uscr_token.py", "uscr.config.toml", "uscr-routing-state.json"):
            path = home / name
            if path.exists():
                path.unlink()
    else:
        state_path = home / "uscr-routing-state.json"
        if state_path.exists():
            state_path.unlink()
    if text and not text.endswith("\n"):
        text += "\n"
    if config_path.exists() or text.strip():
        config_path.write_text(text, encoding="utf-8")
    print("purged" if purge else "restored")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("status", "apply", "restore"))
    parser.add_argument("--purge", action="store_true")
    args = parser.parse_args()
    home = codex_home()
    if args.action == "status":
        status(home)
    elif args.action == "apply":
        apply(home)
    else:
        restore(home, args.purge)


if __name__ == "__main__":
    main()
