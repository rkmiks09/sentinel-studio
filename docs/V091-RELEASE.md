# v0.9.1 — recording repair and inventory history preview

## Changes
- Replaced ScriptProcessor capture with direct browser MediaRecorder capture. Decode local audio, select strongest channel and convert to existing 16 kHz PCM format. Live meter and dBFS, actual permission probe, raw microphone mode default. Digital silence is retained briefly for playback but does not invoke transcription. No external voice service.
- Microphone device labels available after permission. Recording remains in browser memory, cleared on scope changes, explicit discard or five-minute expiry. Local Whisper still requires setup and remains optional.
- Inventory history compares two encrypted imports from the same workspace/account and Region, with stable pseudonyms via a separately generated per-account key. Only completed collection operations with matching counts are compared; missing observations do not establish deletion. Identity key is not proof of actual AWS account identity. Use synthetic examples; live collection remains blocked pending independent pricing/permission review and authorized test.

## Windows acceptance
Stop old server, back up `%LOCALAPPDATA%\SentinelStudioPreview`, extract into a separate folder and run `SETUP_VOICE.cmd` (or reuse complete models/voice-small folder and install dependencies), then `START.cmd`. Use Edge or Chrome on localhost. Test Windows Settings > System > Sound > Input before testing the app. Choose actual microphone after Check microphone, keep raw mode enabled, record 5 seconds, observe meter, stop and listen. If Windows input is silent, repair device/permission before testing Whisper. If Windows captures but Sentinel does not, send the displayed signal metrics (not customer audio). Voice capture is still a release blocker until Windows acceptance succeeds.

## Test results
60 Python tests passed (Linux environment); 2 mocked browser capture flows passed using Node (silent and usable audio); all static JS syntax checks and Python compilation passed. These tests do not establish real hardware compatibility or actual Whisper accuracy. No live AWS or paid AI calls. Browser end-to-end, Windows microphone, provider accuracy, collection cost validation, full encryption and independent security assessment remain open. Not production-ready; no real client data.
