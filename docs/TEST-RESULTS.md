# RC1 current test report

[RC1 release test report](RC1-RELEASE.md#testing-performed-in-development) is the current test result. Historical reports follow.

---

# v0.9.9 current update

See [V099-RELEASE.md](V099-RELEASE.md) for current scope, test results and open release gates. 102 Python tests, 2 mocked capture flows and JavaScript syntax checks passed; live browser navigation was blocked. Previous notes below are historical.

# v0.9.4 test results

Executed `python -m pytest -q`: 92 passed in 6.82s. Executed `node --test tests/test_voice_capture.js`: two mocked capture flows passed (one Node test file). All static JavaScript `node --check` and Python compilation passed. System Chromium launched but navigating to localhost produced ERR_BLOCKED_BY_ADMINISTRATOR. Browser integration, physical microphone and real provider/AWS tests not completed. No paid AI or AWS calls were made. Earlier results below are historical.

# v0.9.3 checks

- Python: 78 passed.
- Node: 2 mocked voice flows passed; all static JS syntax checks passed.
- Chromium: attempted local navigation; ERR_BLOCKED_BY_ADMINISTRATOR. No UI acceptance claim.
- No actual paid AI or AWS calls. No physical microphone testing. See V093-RELEASE.md.

# v0.9.2 checks

75 pytest cases passed; JS syntax checks passed; mocked microphone capture suite passed (2 flows); Python compileall passed. No live AI/AWS calls or browser/Windows hardware validation. See V092-RELEASE.md.

# v0.9.1 preview

See [release notes](V091-RELEASE.md). 60 Python tests and two mocked JavaScript capture flows passed; physical microphone, live provider, AWS and browser end-to-end acceptance remain open. Historical information follows.

# v0.9.0 test results (2026-12-17)

- `python -m pytest -q`: 50 passed in 5.31s (Linux Python 3.13 build environment).
- `node --check` on all static JS: passed.
- `python -m compileall -q sentinel`: passed.
- Browser E2E: Chromium started, but localhost navigation was blocked by administrator policy. No browser assertions completed.
- Mocked voice diagnostics and VAD fallback, no actual Whisper model inference.
- No live OpenAI or AWS calls. Windows setup, voice recognition, visuals, actual costs and independent security testing remain open.

Older historical results below.

# v0.8 regression results

`python -m pytest -q`: 31 passed. `node --check` on all static JS files: passed. `python -m compileall -q sentinel`: passed. Chromium navigation blocked by administrator policy; browser UI, actual WebGL render, Windows and FPS remain unverified. No paid AI or AWS calls. See V08-RELEASE.md.

Historical v0.6 results follow.

# v0.6.0 test results

- Python pytest: 28 passed in Linux development environment (24 retained tests + 4 new).
- New tests: protected host metrics endpoint, version/static assets, scoped structured offline plan and zero provider execution, excerpt boundaries, duplicate-topic handling.
- Existing tests cover persistence, workspace isolation, encrypted payloads, mocked AI routing and cost guard, blocked-by-default collector, mocked pagination and masking, inventory and public cache mock.
- JavaScript syntax: app.js, council.js, command.js checked with Node.
- Python compileall: passed.
- Browser end-to-end: attempted Chromium/Playwright; localhost navigation failed with ERR_BLOCKED_BY_ADMINISTRATOR before page loaded. No UI acceptance, screenshots, FPS or visual verification claimed for this release. See ACCEPTANCE.md for local test steps.
- No real AWS calls, paid AI calls or live document downloads made. No independent security or Windows hardware tests. Mocked responses are not proof of provider compatibility.

## v0.8.1 voice regression
38 passed (31 retained + 7 voice tests). All static JavaScript syntax checks and Python compilation passed. Speech recognition mocked; actual Windows microphone, voice playback, browser UI and performance remain untested. No paid AI or AWS calls.

## v0.8.3
40 pytest tests passed (38 retained, 2 new static-control/navigation and mocked local voice route tests). JavaScript syntax and Python compilation passed. Browser launch attempted but navigation blocked by administrator policy, so UI end-to-end not verified. Whisper model not downloaded; real inference, Windows speech and playback untested. No live AWS or paid AI calls executed. No production readiness claim.
