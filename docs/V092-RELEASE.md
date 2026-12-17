# v0.9.2 — Investigation routing update (development preview)

## What changed
- Replaced score-only diagnostic selection with explicit, deterministic symptom routing. The first topic is selected by ordered pattern matching; explicit follow-up topics can add up to two secondary playbooks. Retrieved AWS text is reference material, not a diagnosis or an instruction to execute. Unknown requests ask for clarification rather than guessing.
- Added five original summaries and corresponding playbooks: EC2 lifecycle, start/launch failure, stuck stopping, status checks and SSM connectivity. Source URLs checked against official AWS documentation on 2026-12-17. No full documentation copied or downloaded in this build.
- Follow-up state reports (e.g. “It is stopped”) refine EC2 routing and the next evidence request; they remain unverified operator reports. Other observations may add explicit secondary topics. This is bounded pattern matching, not a general conversational reasoning model.
- Next-check card shows routing label, provenance, assigned specialist, evidence, navigation and safety. Selecting a saved case reconstructs its offline plan; automatic voice narration is not triggered on selection. Continue selected case action reuses the existing case. RCA uses the same diagnostic planner.
- Voice capture/transcription implementation is unchanged from v0.9.1. User confirmed recording works on their laptop; transcription accuracy and spoken response still need validation. No new speech packages or model downloads are required by the update itself. A fresh virtual environment may need the existing optional voice dependencies.
- All earlier modules retained, including budget guard, optional council, memory, backup, inventory/drift and renderer. No schema migration, external model call, AWS call, new dependency or pricing change in this release.

## Validation
- Python: `python -m pytest -q` — 75 passed (including existing regressions and 15 new routing/flow test cases).
- JavaScript: `node --check` on all static JS — passed; `node --test tests/test_voice_capture.js` — 1 suite passed, covering 2 mocked capture flows.
- Python compileall passed. Browser/Windows UI and actual microphone/inference not exercised in this environment.
- Example regression: `AWS EC2 instance is not running` routes to lifecycle first, not EBS. Continue with `It is stopped` and next evidence asks for state reason, time and existing stop event/schedule.

## Open gates
Live AI calls and quality, full AWS documentation coverage, real collector permissions/pricing, full metadata encryption, independent security review, production incident validation, voice accuracy/playback, advanced 3D and Windows performance remain open. No real client data until approved and security-tested. Estimated budget is not a guaranteed billing cap. No claim of stable v1.0 or Enterprise readiness.
