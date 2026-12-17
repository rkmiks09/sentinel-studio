# v0.8.1 — Atlas local voice interface

This incremental release preserves the v0.8 application and database path. It is not the planned v0.9 security release and is not production-ready.

## Usage (Windows)
1. Stop the earlier server and back up `%LOCALAPPDATA%\SentinelStudioPreview`. Extract this release into a new directory and run `START.cmd`.
2. Select an invented workspace and account; unlock the vault. In **Atlas / Live Intelligence**, find **Voice command** beneath the question input.
3. Press **Check voice support** to enumerate installed Windows desktop speech recognizers. Select an available language. The application uses .NET Framework System.Speech through the fixed Windows PowerShell executable, with no change to execution policy.
4. Press **Speak to Atlas** and say one short question. The recognition session is bounded to 16 seconds, including helper startup. Review and correct the resulting draft. Choose a starting specialist and click Create investigation, then Offline investigation plan (no cloud AI). Speech never submits or executes an action automatically.
5. Pick an installed local playback voice; press Test Atlas voice, Read local plan or Read last AI finding. Optional narration reads newly generated local plans, single AI replies or the final successful reply after a completed council run, not saved history. Stop playback at any time. Long playback is capped to the first 2,200 characters and 120 seconds; the full text stays on screen.

## Privacy and limits
- No voice recording files are created by Sentinel; transcripts are drafts until explicitly saved in the existing case workflow. Microphone recognition uses installed Windows desktop engines only. The fixed helper does not receive application API credentials. No remote speech recognition or remote TTS fallback is implemented. Browser playback selects only voices marked local by the browser. Operating-system privacy and installed speech engines remain outside application control.
- No always-on microphone, wake-word detection, interruption/barge-in or continuous natural conversation. Closing or hiding the page discards any returned draft and stops playback; an already started microphone helper may continue until its short timeout. Audio may be audible to others nearby.
- The animated bars are activity indicators, not a measured waveform. No actor voice cloning. Voice availability, Hindi/English recognition, pronunciation, latency and quality depend on installed languages, microphone and browser. Mixed-language dictation is not guaranteed. If unavailable, check Windows Settings > Privacy & security > Microphone and Windows language/speech features, and use typed input meanwhile. Do not disable security controls.
- Voice does not change the AI authorization flow, AWS permissions, case budget, or security posture. Local plans still use the limited existing knowledge engine. OpenAI analysis remains optional and paid. No real client data before approval and independent security testing.

## Validation
38/38 pytest tests passed on Linux, including seven added tests with mocked speech output: authorization, origin and explicit consent, input restrictions, draft-only behavior and no budget usage, safe failure / lock release, voice assets. JavaScript syntax and Python compilation passed. Actual Windows microphone recognition, local browser speech playback and UI acceptance not tested in this environment. No live paid AI or AWS calls during development. Test on the target laptop before relying on this feature.
