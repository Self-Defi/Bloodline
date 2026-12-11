# Bloodline engineering instructions

- Confirm the checkout and branch before editing. Never overwrite local uncommitted work. Do not assume a branch in the Windows workspace exists on GitHub.
- Use isolated branches and reviewable pull requests. Keep the current receptionist, business policy, voice, and model intact unless an approved, tested change requires otherwise.
- Consult the official LiveKit SDK and OpenAI Realtime docs for the versions actually installed. Record baseline and candidate versions; do not equate a dependency lower bound with a deployed version.
- Use synthetic identities and prompt fixtures for tests. Never include credentials, transcripts, or customer records in source, logs, or reports.
- Preserve configured greeting and its opening sequence, no unauthorized pricing or booking promises, and callback-only escalation where transfer routing is absent.
- Run focused unit tests plus the applicable full suite before opening a change for deployment. Distinguish deterministic checks from agent simulations, automated evaluations, and measured end-to-end performance.
- Do not change SIP/Telnyx routing, start an outbound call, enable live data capture, or deploy to a live environment without verified readiness and the user's authorization.
