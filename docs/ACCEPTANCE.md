# Windows operator acceptance — v0.6

Use only invented workspaces/accounts, test screenshots and bundled synthetic inventory. Stop old version, back up data and open v0.6 in a separate folder. Leave AI disabled and do not execute a live collector.

| Check | Action | Expected |
|---|---|---|
| Launch | Run START.cmd | Local UI opens; 27 registered; private token URL works |
| Universe | Select Neural Universe; drag, scroll, click nodes, Reset camera | Visible rotating core and orbit; selected profile updates |
| Office | Virtual Office; count directory entries; click Nexus | 27 workstations and profile Nexus |
| Render settings | Eco, Balanced, Detail, Animation off | Animation changes/stops; no backend feature loss |
| Fullscreen | Enter, then Esc | Stage enters/exits fullscreen if browser allows |
| Professional | Select Professional | Graphics hidden, investigation controls accessible |
| Host health | Observe after 5–10 seconds | CPU/RAM/free RAM/backend RSS displayed or unavailable; GPU not measured |
| Scope | Create Test A + account; create Test B + account | Separate histories |
| Simulation | Initialize availability simulation; Run; switch back to Universe | Recorded synthetic handoffs; no claim of actual AI |
| Council | Unlock vault; select Nexus; create an ALB case | Case saved under selected specialist |
| Offline plan | Click Offline investigation plan | Ordered evidence checklist, source URLs, safety, cost, validation and rollback notes |
| Knowledge | Search ALB unhealthy | Relevant notes and optional cached excerpt |
| Inventory | Import bundled synthetic-inventory.json in ready case | Four expected observations, no AWS request |
| Scope switch | Change workspace/account, then return | No prior-scope case shown while other scope selected |
| Vault | Lock and unlock | Case content disappears on lock and reappears with correct passphrase |
| Restart | Stop with Ctrl+C; rerun and unlock | Existing data persists |
| Budget | Observe estimated INR budget | Offline work does not consume it |
| Performance | Record Task Manager CPU, RAM, GPU with VS Code and browser open | Compare Eco vs Balanced and Professional; record actual readings |

Do not share terminal private session URL, API key or vault passphrase. If any check fails, preserve backup and report the exact error or sanitized screenshot. Real provider and live collector acceptance are separate future gates.
