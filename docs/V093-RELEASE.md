# v0.9.3 — Conversational Intelligence (development preview)

## Delivered in this release
- Atlas conversation-first UI: the same composer sends a new local case or a follow-up to the selected case. New conversation explicitly starts a separate incident. Operator messages, recorded local replies, saved evidence and AI findings appear in one thread. Detailed diagnostic plan remains adjacent on wider screens and below on narrow screens. Existing knowledge, simulation, agent and office screens are retained.
- POST local-turn persists encrypted local answer snapshots with evidence IDs, an optional operator observation committed in the same transaction, and request-ID deduplication. Up to 24 saved local turns and the existing 12 non-local-item limit per case; no paid requests. Selecting a case restores recorded replies; it does not pretend old answers were newly generated. Older cases without saved local replies still support Run local plan.
- Explicit ALB target reason-code branches request next evidence for timeout, response mismatch, failed health checks, not-in-use and initial checking. They are deterministic prompts, not diagnosis. EC2 lifecycle routing is preserved.
- Saved screenshot preview is local and requires the unlocked vault, authenticated session and matching workspace/account/case. A single screenshot per case remains supported. Offline screenshot interpretation is not implemented.
- Printable standalone HTML RCA export (browser print to PDF), with issue, evidence, local checks, saved conversation, unverified AI findings, attested outcomes, release checklist. Escaped text, no active script or external resources; export is plaintext and requires review/redaction. No native PDF generator.
- Existing local voice capture mechanism preserved; optional automatic narration now reads the latest next check instead of an entire plan when available. Full plan narration remains available.

## Test results (this release)
- `python -m pytest -q`: 78 passed.
- `node tests/test_voice_capture.js`: 2 mocked microphone flows passed.
- `node --check` for all static JavaScript: passed.
- Attempted actual Chromium navigation to a temporary local Uvicorn server. Browser policy returned `ERR_BLOCKED_BY_ADMINISTRATOR`; no end-to-end UI pass claimed. Backend/API tests used synthetic fixtures; no live AWS, AI or microphone inference performed.

## Windows acceptance steps
1. Stop previous server, back up `%LOCALAPPDATA%\SentinelStudioPreview`, extract separately, run START.cmd. Use synthetic data only.
2. Select client/account and unlock. Select New conversation. Send `EC2 instance not running`. Expect state-first reply. Send `It is stopped` in the same composer. Expect StopInstances evidence request; the same case should contain both messages and both replies. Reload and select the saved case; verify history.
3. Start another conversation with `ALB targets unhealthy`. Follow up `Target.Timeout`; verify request for health-check timing, port, app listening state and security path. No API usage.
4. Expand evidence tools, attach a dummy screenshot, save it and view/hide it in the thread. Offline reply must not infer the screenshot contents.
5. Expand Resolution, memory & RCA and export printable RCA. Open exported HTML locally, review and press Ctrl+P / Save as PDF.
6. Check microphone and record a dummy question; review transcript, send, test optional narration. Voice hardware and local model quality still require actual Windows testing.

## Outstanding gates
Live model/vision quality and model availability, cost estimation versus provider charges, comprehensive documentation and advanced independent RCA validation, collector pricing and authorized live account verification, full data/metadata encryption and independent security testing, Windows end-to-end performance, premium full 3D office, wake word/continuous voice, full digital twin, enterprise deployment. No customer data or production use before approval and validation. API budget remains estimated, no automatic paid fallback. Version 0.9.3 is not production readiness certification.
