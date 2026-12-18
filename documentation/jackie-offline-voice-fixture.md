# Workshop voice fixture (offline)

Run from the repository root with the project dependencies installed:

```shell
python -m receptionist.workshop_voice_fixture --repeats 10
python -m pytest -q -p no:cacheprovider --disable-socket --allow-unix-socket tests/test_workshop_voice_fixture.py
```

The fixture drives LiveKit's real LLM fallback adapter with two in-memory fake providers. It checks a healthy primary, an invalid-model-style error before output, and an error after a partial response. The partial case must not replay or fall back after emitting a chunk. No real credentials or provider requests are used. The JSON p50/p95 measures only time to a fake chunk through the local adapter. It is **not** STT latency, real first-token latency, first audible audio, end-to-end latency, or a production SLA.

This fixture is not imported by the active receptionist or its deployment configuration. It does not change the current OpenAI Realtime voice or Telnyx routing. AssemblyAI, Deepgram, Gemini, Cartesia, and candidate TTS backup adapters are not installed or invoked by this fixture. Before live comparison: verify provider/model availability and regional/privacy requirements, explicitly authorize a capped test, use a separate job with synthetic content, and measure equivalent scripted calls on the unchanged Realtime baseline and the candidate. Time user-end-of-speech through first audible audio, plus separate first model output/tool latency and per-lane spend. Include interrupted turns, background speech, timeouts and failure after partial output; retain the baseline until staged caller and owner acceptance.

Native fallback plumbing reference: [LiveKit configurations and error handling](https://docs.livekit.io/agents/logic/sessions/).
