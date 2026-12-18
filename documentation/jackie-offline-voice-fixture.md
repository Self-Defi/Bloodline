# Workshop voice fixture (offline)

Run from the repository root with the project dependencies installed:

```shell
python -m receptionist.workshop_voice_fixture --repeats 10
python -m pytest -q -p no:cacheprovider --disable-socket --allow-unix-socket tests/test_workshop_voice_fixture.py
```

The fixture drives LiveKit's real LLM fallback adapter with two in-memory fake providers. It checks a healthy primary, an invalid-model-style error before output, and an error after a partial response. The partial case must not replay or fall back after emitting a chunk. No real credentials or provider requests are used. The JSON p50/p95 measures only time to a fake chunk through the local adapter. It is **not** STT latency, real first-token latency, first audible audio, end-to-end latency, or a production SLA.

This fixture is not imported by the active receptionist or its deployment configuration. It does not change the current OpenAI Realtime voice or Telnyx routing. AssemblyAI, Deepgram, Gemini, Cartesia, and candidate TTS backup adapters are not installed or invoked by this fixture. Before live comparison: verify provider/model availability and regional/privacy requirements, explicitly authorize a capped test, use a separate job with synthetic content, and measure equivalent scripted calls on the unchanged Realtime baseline and the candidate. Time user-end-of-speech through first audible audio, plus separate first model output/tool latency and per-lane spend. Include interrupted turns, background speech, timeouts and failure after partial output; retain the baseline until staged caller and owner acceptance.

Native fallback plumbing reference: [LiveKit configurations and error handling](https://docs.livekit.io/agents/logic/sessions/).

## Opt-in modular session assembly

`workshop_modular_session.isolated_modular_session` builds one independent `AgentSession` from caller-owned, preconstructed primary/backup pairs for STT, LLM, and TTS. It rejects missing/duplicate pairs, nonstreaming STT/TTS, and explicit VAD turn detection without a VAD. Nothing is registered by the receptionist worker. Connecting that session to any room is an operator step; the factory’s SDK start wrapper forces `record=False`. That wrapper is not a verification of account-level recording, telephony, or provider retention.

The factory sets no internal per-provider retry on the SDK adapters and 3-second attempted timeouts for STT/LLM; TTS uses SDK connection timeouts. The SDK can still open a background recovery probe, and these adapter settings are not total-turn deadlines. Both speculative LLM/TTS are off by default. Explicitly enabled LLM preemption is capped at one retry; optional preemptive TTS requires LLM preemption. Endpoint mode is provided through the tested `turn_handling` API, including an optional semantic detector object, but Silero and multilingual semantic model plugins are not installed or tested here.

The new offline tests drive batch and streamed STT/TTS through their actual SDK fallback adapters. Streaming STT proves subsequent frames go to the backup after connection failure; it does not prove input audio is replayed across the switch. If a real failure loses part of an utterance, Jackie must ask the caller to repeat rather than guess. TTS checks count exactly one fixture audio payload after primary failure before output. The earlier LLM fixture separately tests failure before emission and no replay after partial output.
