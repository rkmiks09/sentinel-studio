# Sentinel Studio v0.9.0 — Professional preview

Release date: 2026-12-17. Base: v0.8.3 ZIP. This is an incremental development release, not a production approval. The previous 27 agents, account workspaces, simulation, vault, optional cloud AI, collector, experience, office, WebGL core and knowledge tools remain in place.

## What changed

- Voice: numerical input levels (peak and RMS dBFS), retained in-memory clip with local playback/retry/discard controls, five-minute retention and context-change cleanup; optional raw microphone mode; bounded gain for quiet speech; distinct silent/quiet/no-reliable-speech errors; second decoding pass without the VAD filter only if sufficient signal exists; uncertain/low-quality segments rejected. No cloud audio calls. Every transcript is an editable draft, including fallback text. Audio quality metrics are signal metrics, not evidence of speech. Model and microphone performance are not guaranteed. The model download is optional; an existing model directory is recognized by setup.
- Atlas: main actions next to question; one-click local follow-up on the selected case (including cases with exhausted AI attempts); previous question and observations are used in local lookup. Related operator-attested historical resolutions are retrieved automatically from the current account, excluding the current case, up to 3 results from the latest 500 records. Historical matches and inventory findings are explicitly unverified for the current incident; not automatically sent to OpenAI. No automatic root-cause confirmation. 
- Knowledge: 23 starter summaries, 17 detailed service/topic playbooks, 36 individual checks. EFS and TGW source references were checked on AWS public documentation, along with ECS and RDS troubleshooting references. The cache is still opt-in; no public content downloaded into this ZIP. Not a comprehensive AWS library. 
- RCA: readable plain-text draft export in addition to JSON. Export requires confirmation and is unencrypted. No PDF export or external transmission. 
- Visual: domain-grouped 3D projected nodes, understated group count legend, two-light metallic WebGL core shading, quieter results styling. Command center and office remain projections; full hardware-accelerated environment and premium aesthetic acceptance are pending.
- Security: API authentication checked before body processing; capped streamed request bytes; generic validation errors to avoid echoing secrets or audio; browser permissions policy; rate limiting on repeated invalid vault passwords; interrupted final AI turn is not reopened. These are defense-in-depth, not a security certification. Previous metadata remains plaintext.
- Recovery: local verified SQLite snapshot through `BACKUP.cmd` or Python module; integrity and foreign-key checks, no overwrite, isolated recovery drill supported. SQLite payloads keep existing encryption; metadata is still plaintext. Keep the vault passphrase separately; backups are sensitive. Public knowledge cache and model files are not included in a database snapshot (they can be recreated or manually copied). Do not run two servers against the same data directory.

## Install / upgrade

Stop the old application using Ctrl+C. Back up `%LOCALAPPDATA%\SentinelStudioPreview` in its entirety before upgrading. Extract into a new directory, e.g. `E:\SENTINEL AI v0.9`. Keep previous ZIP/folder. Run `START.cmd` to set up the base environment. For voice, run `SETUP_VOICE.cmd` (internet and disk space required) and launch again. If the v0.8.3 model files already exist, stop both servers and copy only the previous `models\voice-small` directory into the new project's `models\voice-small` before running setup. Do not copy the old virtual environment. Do not share private session URLs, passwords or keys. No recharge needed for voice and local knowledge.

### Voice acceptance

1. Select invented client/account, unlock vault, Atlas. Expand Voice setup & language; select Local Whisper and Check microphone. Grant microphone permission only to the local app in Chrome/Edge. Choose correct input and English first.
2. Record 5–10 seconds: “Atlas, check EC2 target health.” Stop & transcribe. Read input metrics; if no transcript, listen to the recording. If playback is quiet, select another microphone and adjust Windows Sound → Input; if playback is clear but transcription fails, retry in English or Hindi, or use raw microphone mode on a new recording. Never submit an incorrect draft. Discard recording after checking. Do not use real customer audio.
3. Test that playback/recording stops or is cleared when switching case/workspace/view, locking vault, or hiding the tab. Verify retry does not submit any investigation or paid request. Whisper is optional; type instead if it fails. The existing Windows fallback remains available, with limitations.
4. Test local follow-up: new case “EC2 instance running but ALB target unhealthy”, run local plan, add a note about target health using Add to selected case & investigate. Confirm same case and updated plan. Record a synthetic operator-attested resolution, create a second similar case in the same account, confirm historical match; check a separate account has no match.
5. Command center: check 27 nodes, five domain groups excluding Atlas, profile selection, camera and Eco mode. Verify visual/FPS on the actual laptop; no browser rendering benchmark is available for this build.

## Backup / isolated recovery

With server stopped, in project directory:

```powershell
.\BACKUP.cmd
```

It prints a snapshot location under the local application `backups` directory. Verify a specific copy with:

```powershell
.\.venv\Scripts\python.exe -m sentinel.backup --verify "FULL-PATH-TO-BACKUP.sqlite3"
```

Create a recovery drill in a NEW directory (no in-place restore):

```powershell
.\.venv\Scripts\python.exe -m sentinel.backup --restore-test "FULL-PATH-TO-BACKUP.sqlite3" --test-dir "E:\SentinelRecoveryTest"
.\.venv\Scripts\python.exe -m sentinel --data-dir "E:\SentinelRecoveryTest" --port 8766
```

Unlock using original vault passphrase; verify test data; stop when finished. Never point two app instances at one database, and never delete live data to restore a backup. Test database integrity alone does not establish that every encrypted payload is recoverable. No full disaster-recovery or Windows filesystem ACL testing yet.

## Tests and acceptance gates

50 automated Python tests passed in the build environment (includes mock provider and voice-worker paths, synthetic inputs, HTTP auth/isolation/limits, backup/restore, budget and restart). JavaScript syntax and Python compilation checks passed. Browser launched but navigation to localhost was blocked by administrator policy (`ERR_BLOCKED_BY_ADMINISTRATOR`); no completed browser end-to-end test. Actual Windows microphone and Whisper inference, Windows setup, visuals, real model responses, screenshots, actual API invoices, AWS collector, and production security are not verified. No paid AI or AWS account API calls were made.

Remaining release gates: actual Windows voice acceptance, long-term performance, live funded AI reasoning test with approved synthetic data, full corpus accuracy evaluation, collector per-operation pricing/permissions and approved test-account execution, comprehensive AWS corpus, advanced cross-snapshot resource identity, full metadata encryption/access controls/key lifecycle, dependency audit and independent security assessment. Optional cloud model budget is estimated, not a provider billing cap. Wake word, natural continuous voice and fully rendered professional office remain pending. Enterprise is architecture-only. Do not use real client data or expose server externally until approved security gates are met. v1.0 remains blocked.

Source references for new local troubleshooting summaries (original engineering notes, not verbatim docs):
- https://docs.aws.amazon.com/efs/latest/ug/troubleshooting-efs-mounting.html
- https://docs.aws.amazon.com/vpc/latest/tgw/how-transit-gateways-work.html
- https://docs.aws.amazon.com/AmazonRDS/latest/gettingstartedguide/connecting-troubleshooting.html
- https://docs.aws.amazon.com/AmazonECS/latest/developerguide/stopped-task-errors.html
