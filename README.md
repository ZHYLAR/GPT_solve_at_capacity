# GPT_solve_at_capacity

Codex 遇到 Selected model is at capacity 时，用技能 `codex-uscr-routing` 启用或恢复 `us_cr` 路由。

```bash
python3 codex-uscr-routing/scripts/uscr_routing.py status
python3 codex-uscr-routing/scripts/uscr_routing.py apply
python3 codex-uscr-routing/scripts/uscr_routing.py restore
python3 codex-uscr-routing/scripts/uscr_routing.py restore --purge
```
