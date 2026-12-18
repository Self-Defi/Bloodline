# Jackie: call artifact safeguards (staged candidate)

Bloodline's `agent.call_artifacts: disabled` makes optional audio and transcript capture fail closed for this candidate. It suppresses the legacy recording announcement and explicitly passes `record=False` to `AgentSession.start` (Agent Insights per-session collection). The application also skips transcript capture and disk writes, Egress starts, and post-call AI summaries under this policy. Callback notes are still produced through the configured file channel; the agent no longer treats a deferred email as evidence that it saved a callback. Other tenants retain their existing configured behavior.

This is **not** a recording opt-in feature. Agreeing, declining, or changing an answer cannot activate recording in this mode. Do not set the policy to `configured` to simulate affirmative consent. An eventual opt-in design must first verify region/client policy and actual recording controls; Agent Insights settings at session start do not authorize in-call Egress, and a recording preamble is not proof of consent.

## Before any staged external dial

- Reconcile the real Windows checkout, configuration overlays, deployed revision and pinned SDK with this exact candidate. Confirm the effective artifact policy without printing credentials, absolute private paths, or real caller details.
- In authorized test accounts, independently confirm room auto-Egress, provider-side recording (including Telnyx), and project-level log exports are not capturing customer audio or content. `record=False` does not change provider retention, telephony settings or application logging.
- Use only a designated test route and synthetic caller, plus a temporary callback sink. Verify the greeting, quote prohibition, no live transfer, and one useful callback record without an audio asset, transcript, recording link or call summary. Test a missing sink and a failing sink; neither may produce a success claim.
- Retain the previous revision and existing routing. Roll back only via the approved procedure; production deployment and customer-facing behavior remain behind owner acceptance and approval.

References: [LiveKit session recording options](https://docs.livekit.io/reference/agents/session-recording-options/), [LiveKit consent recipe](https://docs.livekit.io/reference/recipes/recording-consent/).
