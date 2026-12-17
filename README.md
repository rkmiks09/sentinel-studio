# Sentinel Studio 1.0.0-rc.1 — validation release

**Start here:** [Windows quick start and acceptance test](docs/RC1-QUICKSTART.md). [Current release changes, test results and stable-release blockers](docs/RC1-RELEASE.md). The notes below are retained historical documentation from v0.9.9; where they conflict, the RC1 docs take priority. Use only invented or approved sanitized test data. This is not a production-ready release.

---

# Current release: Sentinel Studio v0.9.9

Read [Combined 0.9.5–0.9.9 preview](docs/V099-RELEASE.md) first. 102 Python tests passed; 52 starter knowledge notes, 11 collector operations in strict planning mode, evidence-linked engineering calculations, estimated next-turn spend and UI/WebGL refinements. Browser end-to-end, live AI/AWS and real Windows voice acceptance remain pending. Synthetic data only. Previous release notes below are historical.

# Current release: Sentinel Studio v0.9.3

See [Conversational Intelligence release notes](docs/V093-RELEASE.md) for current workflow, 78 passing automated tests, two mocked voice tests, browser test blocker and acceptance steps. Earlier instructions below are historical where superseded. New conversation starts a separate case; Send to Atlas continues the selected case or creates a new one, with no paid AI calls. Voice setup and the existing data path are unchanged. Synthetic data only.

# v0.9.2 preview

Investigation routing update. See [release notes](docs/V092-RELEASE.md). Back up the existing data directory and run START.cmd from the new folder. Preserve the voice model from the old folder if already downloaded; SETUP_VOICE.cmd installs the optional voice dependencies for a fresh environment. Test only with synthetic data.

# v0.9.1 preview

See [release notes](docs/V091-RELEASE.md). 60 Python tests and two mocked JavaScript capture flows passed; physical microphone, live provider, AWS and browser end-to-end acceptance remain open. Historical information follows.

# SENTINEL STUDIO v0.9.0 — Professional preview

**Start here:** [v0.9 release and upgrade instructions](docs/V09-RELEASE.md). The new release prioritizes voice diagnostics, same-case follow-up, account-scoped memory, backup/recovery and security. Keep existing data backed up. Use synthetic or sanitized test data only. Browser and Windows voice acceptance remain open. Older sections below are retained for history and may mention earlier version numbers or counts; use the v0.9 release notes as authoritative. The new library has 23 starter topics and 17 detailed playbooks.

Quick start: stop old server; back up complete `%LOCALAPPDATA%\SentinelStudioPreview`; extract to a new directory; run `START.cmd`. For local voice, run `SETUP_VOICE.cmd` first, then `START.cmd`. No AWS or paid AI calls required.

# v0.8 update — Operations Intelligence

See [v0.8 release notes](docs/V08-RELEASE.md) for new experience/RCA features, visual redesign, tests and limitations. Earlier sections describe the retained v0.6 foundation.

# Sentinel Studio v0.6.0 — Neural Command Center preview

Combined v0.5/v0.6 upgrade of v0.4; all earlier modules retained. Local-first, opt-in cloud AI. **Synthetic or sanitized test data only. Not production-ready.**

## Windows upgrade

1. Stop v0.4 (or any earlier version) with Ctrl+C in its original terminal. Do not run old and new versions simultaneously.
2. Back up the complete `%LOCALAPPDATA%\SentinelStudioPreview` directory after stopping. Keep the existing vault passphrase. No recovery mechanism exists.
3. Extract this ZIP into a new folder, e.g. `E:\SENTINEL AI v0.6`. Open the folder containing `START.cmd` in VS Code.
4. Run in PowerShell:

```powershell
.\START.cmd
```

Python and internet for first dependency installation are required. No Docker, Node server, paid API or AWS login is needed. Use the private session URL printed in the terminal if the browser does not open. The backend binds to 127.0.0.1:8765. Existing workspace, vault and knowledge data is reused; no destructive migration is performed by this release. Restore your backup before downgrading.

## v0.6 command views

- **Neural Universe:** wireframe rotating reactor, 27 shaded agent entities, orbital geometry, click/drag/zoom, recent recorded-handoff animation. History is not proof of active work.
- **Virtual Office:** 27 projected workstation models, selectable agent directory, same recorded handoffs, camera controls. This is a visualization, not independent running AI processes.
- **Agent Council:** select a starting specialist, create a case, use offline plan or optionally authorized AI turns. AI messages and synthetic protocol events have separate timelines. Switch to AI case timeline to show persisted AI handoffs; unlock the vault first.
- **Knowledge Center:** searchable local notes and optional cached documentation.
- **Professional:** graphics hidden; case and knowledge tools remain available. Fullscreen works where browser supports it. Eco (15 FPS target), Balanced/Detail (30 FPS targets), Animation off. Measured FPS is browser dependent. Hidden-tab rendering is paused. Host CPU/RAM and backend RSS refresh every five seconds; GPU not measured. High host memory pressure can switch graphics to Eco. Backend RSS excludes browser and other processes.
- Structured offline plans have six detailed service playbooks (ALB, EC2, VPC, IAM, Backup, Cost), plus generic reference-based steps for other matched topics. They request specific evidence rather than asserting a cause. The library is still 21 starter topics.

## No-cost test

- Select an invented client alias and account, unlock your vault.
- Create a fresh council case: `EC2 is running but ALB targets are unhealthy; request evidence and safe troubleshooting.`
- Click **Offline investigation plan · ₹0**. The result is a lexical/rule-based checklist with references, not an AI diagnosis.
- Search **AWS Knowledge Core** for `backup KMS`, `ALB unhealthy`, or `IAM access denied`.
- Import `samples/synthetic-inventory.json` into that case. It is invented data: expect four local check flags (unencrypted EBS, unattached EBS, public IP, world-source admin ingress). No AWS or AI calls.

## Public AWS documentation cache (optional)

21 original starter troubleshooting summaries are included, NOT the complete AWS documentation. The optional command fetches the fixed 21 official public pages one at a time into a separate SQLite database, skips failed pages, and never uses account credentials or sends case content. Review AWS documentation terms before caching; do not redistribute downloaded text. Internet is needed to fetch; local search works afterward. Reference URLs may redirect or become stale; redirects are deliberately not followed. No live fetch was performed during build tests.

```powershell
.\.venv\Scripts\python.exe -m sentinel.knowledge_sync --all --accept-public-docs-cache
```

Use `--topics alb ec2 backup iam` instead of `--all` for a smaller download. No restart needed; results include cached dates. Search is lexical, not vector-based. Local LLM integration is not included.

## Optional OpenAI after funding and authorization

AI disabled by default. Existing environment variable setup still works. Use invented data until security review is complete. In PowerShell with server stopped:

```powershell
$secure = Read-Host 'OpenAI API key' -AsSecureString
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try { $env:SENTINEL_OPENAI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) }
finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
$env:SENTINEL_ENABLE_AI = '1'
.\START.cmd
```

Create a fresh case. Quality routing selects Sol for orchestration, RCA, security, architecture, review and image requests, Terra for other specialists; Deep selects Sol; Economy selects Luna. Single turn requires checkbox approval; **Run remaining council turns** authorizes up to four remaining calls, including the attached screenshot on each turn if selected, and stops on error or completion. No automatic retry. Old cases with exhausted attempts remain exhausted. No actual AI calls in development tests. Model access, response quality and latency are unverified live. Guardian is another role, not independent proof. Max output token request: 2500 including reasoning where applicable. Errors are sanitized.

The ₹2500 local monthly estimated budget reserves cost before each call and settles using token usage if known. Unknown/failing requests retain reservations. Standard token rates as documented on 2026-12-17 and a fixed ₹110/USD planning assumption are used; this is not live FX or an invoice. Taxes, cache writes, image billing and provider-specific charges can differ. v0.2 usage and calls outside this version are excluded. Not a guaranteed provider-side spending cap. Keep auto-recharge off and check provider usage; provider project budgets may be alerts rather than hard limits. No automatic fallback. Pricing: https://developers.openai.com/api/docs/pricing .

## AWS collector preview

Default strict plan makes **zero AWS calls**; all six candidate operations are blocked because operation-specific zero-cost pricing was not established. Test safely:

```powershell
.\.venv\Scripts\python.exe -m sentinel.collector --region ap-south-1
```

Candidates: EC2 instances, EBS volumes, VPCs, subnets, security groups and route tables. No mutation or secret reads. No billing, logs, object scans or metrics APIs. No real AWS calls in tests. Live collection remains unverified. **Do not run in a client environment until company/customer authorization, exact API pricing, execution environment cost review and security approval are obtained.** Read-only is not proof of free. Optional reviewed execution is separate from strict plan mode, trusts operator-supplied pricing evidence, and cannot guarantee zero charges. It requires optional boto3 requirements, existing authorized credentials, a completed Region-specific review file (example intentionally disabled), fresh date and explicit `--execute-reviewed`. SDK credentials may refresh. No role creation or automatic upload. Output uses selected fields, per-run pseudonyms, capped pages, no raw tags/IPs/credentials; cross-run ID correlation unavailable. JSON is plaintext until imported. Review and protect it before transferring. Encrypted case import stores the raw inventory locally; only counts are included with approved cloud requests. Local flags are observations, not a security verdict. Plan emits API and pricing references.

## Limitations

- No local LLM, full digital twin, cross-case retrieval, complete AWS library, or enterprise live connectivity.
- Existing SQLite metadata and spend ledger plaintext; encrypted vault content is decrypted in process/UI. No independent penetration test. Localhost is not a complete security boundary. Keep real client data out for now.
- The new renderer is a 3D mathematical perspective projection onto Canvas2D, not hardware-accelerated Three.js/WebGL, photorealistic avatars, or a complete office simulation. Browser and Windows end-to-end tests remain unverified; no FPS/RAM guarantee. GPU measurement is not implemented.
- Do not use for production decisions without human verification and sufficient evidence.

## v0.8.1 Atlas voice interface
See [Voice release and Windows setup](docs/VOICE-RELEASE.md). Local microphone recognition is optional, push-to-talk, bounded and draft-only. Local browser playback requires an installed voice. No cloud audio service or paid fallback. Existing OpenAI approvals are unchanged. This is a preview, not a verified hands-free assistant.

## v0.8.3 — Investigation-first UI and local voice

1. Stop the old server and back up `%LOCALAPPDATA%\SentinelStudioPreview`. Extract this version into a separate folder. `START.cmd` starts normal Studio.
2. Optional improved recognition: double-click `SETUP_VOICE.cmd` once. It installs faster-whisper and downloads the public multilingual small model (allow approximately 2 GB free disk). No OpenAI credits are used. Do not copy downloaded model files into Git. Restart with `START.cmd` after setup.
3. In Edge or Chrome, select the workspace/account and unlock the vault. The Investigation view is now the default. Under the question box, Check microphone, allow browser microphone permission when prompted, then Record question and Stop & transcribe. Review/edit the draft. If automatic language detection is inaccurate, select English or Hindi in Voice setup & language. Mixed Hinglish and AWS acronyms may still be misrecognized. Windows desktop recognition is a fallback.
4. Investigate locally creates a new case and retrieves its offline plan in the adjacent results panel in a single action. It does not call an LLM or AWS. Save case just saves; use Run local plan to regenerate a plan for a selected case.
5. Evidence & observations, Advanced AI and Resolution, memory & RCA are expandable groups. Knowledge library, Agent network, Agent office and System & simulation are independent views. Recorded voice never authorizes external AI or AWS calls. External AI remains approval-gated and optional.
6. Use synthetic examples only. Windows microphone, actual Whisper inference, browser layout, latency and playback still require local acceptance testing. Keep previous release and data backup until satisfied. Never share the private session URL or API key.
