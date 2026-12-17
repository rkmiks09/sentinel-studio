# Sentinel Studio 0.9.9 — combined engineering preview

This replaces the separate proposed 0.9.5–0.9.9 releases. It is based on 0.9.4, not a production release. The existing data directory, voice capture, vault format and four-turn paid council limit are unchanged. No actual paid AI or AWS calls were made in development.

## What changed

- 0.9.5: Atlas automatically routes explicitly supplied structured CIDR, routing, IAM, cost and RPO evidence to the relevant deterministic specialist utility. Results include input hash, evidence reference, limitations and assigned specialist. Saved local replies contain these results; approved paid council requests include bounded result summaries. No free-form AI tool execution or arbitrary commands.
- 0.9.6: collector registry now lists 11 operations across EC2, ELBv2, RDS and Backup. Service-specific pagination, repeated-token/malformed-response detection, masking, selected new observations and snapshot comparison fields. Strict planning mode remains zero-call and all live operations remain blocked until separately reviewed. The operator-reviewed execution option is not independently proven to be free. Do not use with real client accounts yet.
- 0.9.7: enhanced council instructions for evidence, contradictions and review. Added scoped next-turn cost estimate based on the same reservation calculation as execution. Existing explicit consent and optional image attachment remain. Live provider execution and vision accuracy are not verified. One screenshot per case remains a limitation.
- 0.9.8: refined metallic WebGL core, lighting, interface styling, voice shortcut and Ctrl+Enter local send. Working microphone capture is unchanged. Full hardware-accelerated office, natural hands-free conversation and wake word remain pending.
- 0.9.9: expanded to 52 original starter knowledge notes with official reference links, added cross-origin response isolation headers and regression checks. This is not a full copy of AWS documentation. Full database encryption and independent security audit remain open.

## Try it without cost

After backing up `%LOCALAPPDATA%\SentinelStudioPreview`, stop the old server and extract into a separate folder. Open the folder containing `START.cmd`. Run ` .\START.cmd` in PowerShell (without the leading space). Voice dependencies require `SETUP_VOICE.cmd` in a fresh virtual environment; reuse the old `models\voice-small` directory if available. Keep API disabled for local tests.

Use a synthetic workspace/account and unlock the vault. Send an invented EC2 availability question. In the same conversation send:

```
/tool cidr
10.0.0.0/16
10.0.1.0/24
```

Look under diagnostic detail for Nexus / CIDR and the overlap finding. Other tool names: `route`, `iam`, `cost`, `backup`; load the matching example in Knowledge Library / Engineering Workbench. A tool command must be on its own line followed by structured data. Up to five distinct structured inputs per local plan are processed. Invalid inputs are reported, not guessed.

Under Advanced AI use Estimate next turn; no API call or spend reservation is created. The ₹2,500 monthly guard is an estimated local ledger, not a provider billing cap. The planning FX assumption is ₹110/USD, not a live exchange quote. Actual provider rates and model access must be rechecked before live use. The current standard short-context rates for Luna/Terra/Sol were reviewed on 2026-12-17 at https://developers.openai.com/api/docs/pricing.

Collector planning only: `python -m sentinel.collector --region ap-south-1`. No SDK call is made. Do not execute live collection until authorization, privacy, pricing, IAM scope and environment have been reviewed. ELB target groups are not target-health data; backup plan/vault lists are not job history or proof of restore readiness.

Public knowledge cache refresh is opt-in; review usage conditions before running `python -m sentinel.knowledge_sync --all --accept-public-docs-cache`. Some links may be unavailable or redirected. New pages have not all been fetched and validated. Do not redistribute cached documentation.

## Release gates

- 102 Python tests passed; JavaScript syntax checks passed; two mocked microphone capture flows passed.
- All 11 collector operation request parameter shapes validated against locally installed botocore service models; no AWS calls.
- Attempted browser E2E using system Chromium: navigation blocked with ERR_BLOCKED_BY_ADMINISTRATOR. UI, WebGL performance and actual Windows voice must be verified on the laptop.
- No live provider success, real AWS billing verification, independent penetration test, or production incident benchmark. Do not process actual client data yet. No guarantee of zero client charges or unhackability. Full screenshot analysis, broad collector coverage, full knowledge library, natural speech interaction and premium 3D remain unfinished.
- Enterprise remains a separate architecture-only future project. No commercial deployment.
