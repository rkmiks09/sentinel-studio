# Sentinel Studio v0.8 — Operations Intelligence

Development preview, synthetic or sanitized invented data only. Based on the complete v0.6 source package. No paid model or AWS API requests were made in development or tests.

## Visual direction
- Graphite/steel palette, restrained status colors, updated typography and spacing; reduced rotation and removal of invented inter-agent mesh links.
- Native WebGL metallic faceted central core (lit triangles, depth testing, local shaders), composited with the existing interactive Canvas graph. No remote graphics dependencies. Canvas fallback on unsupported WebGL or Eco mode. This is not a fully WebGL-rendered scene. The office remains a projected schematic.
- Renderer type is shown in the viewport footer. Graphics quality, fullscreen and professional mode retained. System reduced-motion preference suppresses automatic rotation and traveling pulses.
- Actual GPU performance, visual quality and Windows compatibility remain unverified. Headless Chromium navigation to both data and loopback URLs returned ERR_BLOCKED_BY_ADMINISTRATOR. JavaScript parsed successfully, not a substitute for browser testing.

## Experience engine (v0.7)
- Unlock the existing vault, choose a workspace/account and case. Add an operator note, screenshot or sanitized inventory. In Resolution & review, record cause, approved action, observed outcome and select evidence IDs. Explicit operator attestation required; it is not independent verification.
- Resolutions are encrypted using the existing AES-GCM vault and scoped by workspace/account/case with authenticated associated data. Additive table migration; no deletion of old content. Search the most recent 500 scoped records by keyword overlap, return up to 10. No cross-account retrieval, no external request, no automatic injection into paid AI context. An operator can manually add a sanitized relevant note if authorized.
- Report includes operator-attested outcomes, evidence metadata, local playbook and explicitly unverified AI findings. Raw image and inventory packages excluded. Export JSON is plaintext after explicit confirmation, so protect and redact it. It is a draft, not automatically client-ready.
- Resource relationships from one imported inventory can be inspected (VPC, subnet, security group, volume, route-table/subnet). Missing nodes explicitly unresolved. No connectivity proof or blast-radius guarantee. Collector uses per-run masked IDs, so identity matching across runs is not supported.

## RCA/validation (v0.8)
- Local report generation, evidence reference checks, explicit review gate and release checklist. Missing resolution means root cause not established. No remediation or automatic change. Guardian and optional paid council from v0.6 preserved, not independently validated on live incidents.

## Remaining gaps / release gates
- Full service documentation corpus, larger verified playbook library, semantic retrieval, automatic permissioned memory retrieval, stable cross-run resource IDs and configuration-drift comparison.
- Full 3D digital twin, fully hardware-accelerated graph and office, professional visual review on target hardware.
- Real provider compatibility, billing estimates vs actual invoice, real screenshot reasoning, real AWS collector permission/pricing review and collection results; no strict zero-cost live AWS operations are pre-verified. Existing model identifiers/rates retained from v0.6, not reverified in this release. No paid API needed for the new local features.
- Independent technical accuracy benchmarks, independent security testing, full metadata encryption, vault recovery and robust enterprise security, Windows launcher and browser regression tests. Do not use actual customer data before approval and security validation.

## Local upgrade
Stop previous server; back up `%LOCALAPPDATA%\SentinelStudioPreview` while stopped. Extract into a new directory; open in VS Code and run `.\START.cmd` in PowerShell. Keep v0.6 backup. The database path is unchanged. Use one server at a time. No API key required for memory/report features. Never send vault passwords or API credentials in chat.

## Tests
31 backend tests passed, including previous 28 tests, version assertion updated to 0.8.0, and 3 new experience/relationship tests. New tests cover encrypted persistence, case evidence ownership, cross-account/workspace isolation, locked vault, report raw-image exclusion, unknown resource references. JS syntax checks and Python compile passed. No browser or target Windows performance verification.
