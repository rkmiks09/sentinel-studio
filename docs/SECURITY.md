# RC1 security status

See [RC1 release security controls and remaining gates](RC1-RELEASE.md). Previous security notes follow; full live DB encryption and independent testing remain open.

---

# v0.9 security update

See V09-RELEASE.md. Added pre-body auth checks, body-size enforcement during read, sanitized validation errors, permission policy, vault unlock throttling, and verified local backup workflow. SQLite metadata remains plaintext, key recovery is unavailable, and independent security/authorization testing remains incomplete. Use only invented/sanitized data. Audio preview is transient in browser memory, cleared after five minutes or context change; no server-side recording persistence or cloud audio transfer. Do not claim secure production readiness.

# Security boundaries — 0.2 preview
Refer to README security and limits for current controls. This is a single-operator development preview, not secure for production client data. Old database records and metadata remain plaintext. New case payloads use Scrypt-derived AES-GCM; key lives in process memory. Provider disabled unless environment opt-in plus per-call approval. Provider gets case text, notes and previous outputs, plus image only with separate selection. No AWS APIs, shell tools, automatic escalation or background requests. Input content cannot grant permissions. Independent penetration testing, secure key recovery, complete encryption, authorization review, dependency vulnerability review and hardened production deployments are not complete.

Voice preview: microphone capture is explicit, bounded and local through the Windows desktop recognizer. Transcripts are untrusted editable drafts, not commands. No audio storage or remote audio fallback implemented. Playback uses browser voices marked local, can be heard nearby, and is stopped on scope changes. Existing data limitations and independent security testing requirements remain.
