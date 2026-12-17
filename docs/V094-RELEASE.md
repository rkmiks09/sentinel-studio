# Sentinel Studio v0.9.4 — Engineering Intelligence

Development preview, not a stable or production-approved release. Based on the v0.9.3 package. Existing database schema, encrypted case storage, Atlas conversation, budget, voice capture, collector, AI approval gates and renderer retained. No added package dependencies. No AWS API calls, paid model requests, or customer data used in development.

## New workbench (Knowledge library)

Select a tool, load its built-in synthetic example and click Run local analysis. All inputs and results are transient (request memory and browser UI); they do not automatically enter the investigation or account memory. Clear when finished. The server authenticates the local session, rejects other origins, validates input sizes and returns generic errors rather than reflecting submitted content. Browser inputs/results are cleared on user-initiated account/workspace changes or clicking Lock. Use invented data only; this is not a hardened environment.

- **CIDR**: IPv4/IPv6 address ranges and overlap; estimated standard AWS IPv4 subnet usable addresses. Canonical CIDRs only, 1–60 lines. Not AWS allocation validation.
- **Routes**: explicit CIDR longest-prefix candidates, including a blackhole route. One supplied table only; equal-prefix ambiguity deliberately unresolved. No prefix list expansion, actual associations, propagation or end-to-end reachability verification.
- **IAM review**: wildcard actions, resources, principals, complement expressions, conditions and deny statements flagged for review. Not an AWS access decision, policy validator or Access Analyzer replacement.
- **Cost variance**: exact decimal aggregation, absolute and percentage changes sorted by net delta, credits retained. Normalized CSV header `service,baseline,current,currency,metric`; no total rows; one currency and one cost metric per input. User must establish matching date ranges, account scope and filters. No current AWS pricing or savings prediction.
- **Backup RPO**: supplied completed recovery-point timestamps compared to operator-specified RPO threshold and explicit time reference. Missing points stay unknown. No proof of backup coverage, restore success or RTO; restore tests may cost money.

## Knowledge and topology

36 starter knowledge topics, up from 28. New original summaries cover CIDR sizing, route priority, IAM policy evaluation, cost metric differences, restore testing, S3 lifecycle charges, log retention and capacity reservations. 22 existing detailed playbooks retained. Full AWS library and offline vision remain pending. Public documentation cache refresh is optional; review AWS usage terms first. Official references embedded with tool outputs and knowledge topics; reviewed public docs during development, but no live AWS calls.

Under Atlas > Resolution, memory & RCA > Inspect resource relationships, a local schematic now groups imported nodes into network, subnet/route, compute, storage/security and other/unresolved. Node selection shows reported links. A resource not present in the import is labeled unresolved. Map limited to 45 nodes and 100 links, with counts shown; selected resource detail capped at 30 relationships. The previous text relationship list is retained. This is not a live digital twin or connectivity proof.

## Upgrade

1. Stop previous Sentinel server. Back up the entire existing `%LOCALAPPDATA%\SentinelStudioPreview` directory while server is stopped; retain old release.
2. Extract this ZIP into a new folder; use the folder containing `START.cmd` as VS Code root. Run `START.cmd`.
3. For optional voice on a fresh environment, copy only the previously downloaded `models\voice-small` model directory from your old release if available, then run `SETUP_VOICE.cmd`. Voice implementation itself unchanged. Open Sentinel using the private URL printed by the launcher in Chrome/Edge.
4. Select Knowledge library > Engineering workbench > each tool > Run local analysis. Examples are synthetic. For topology testing, use `samples/synthetic-inventory.json` in an invented account/case, open Resolution, memory & RCA and click Inspect resource relationships.
5. Optional public documentation refresh: `.\.venv\Scripts\python.exe -m sentinel.knowledge_sync --all --accept-public-docs-cache` (after reviewing public documentation terms). This attempts the fixed official pages; check downloaded/failed counts. Do not treat the entire library as downloaded.

## Verification and release gates

- 92 Python tests passed (including prior regression suite and new tools/auth/no-spend/error tests). Python compilation and JavaScript syntax checks passed. Existing mocked microphone capture scenarios: two passed. All tests used synthetic data.
- Chromium launch succeeded, but live local HTTP browser navigation was blocked by administrator policy (`ERR_BLOCKED_BY_ADMINISTRATOR`). No end-to-end UI or topology rendering verification; Windows testing needed.
- No live AI response quality or AWS collector pricing/permission verification; no full encryption coverage or independent penetration testing. No real client data. Actual voice transcription quality and performance remain unverified. Premium cinematic graphics and full 3D office still incomplete; topology is an SVG schematic, not WebGL.
- Existing ₹2,500 estimated AI budget retained; not an invoice guarantee. Tools do not incur AWS or AI API charges. Live model availability/prices not reverified in this release. No automatic provider or account connection.
- Next: evidence-linked tool results, broader collector scope and cost verification, actual live AI accuracy tests, security review, advanced visualization and Windows end-to-end tests. Do not mark v1.0 ready merely because version number is close.
