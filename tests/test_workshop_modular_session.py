import asyncio
from unittest.mock import AsyncMock, Mock, patch

import pytest
from livekit import rtc
from livekit.agents import APIConnectOptions, APIStatusError, AgentSession, stt, tts, vad

from receptionist.workshop_modular_session import isolated_modular_session
from receptionist.workshop_voice_fixture import _FixtureModel


class SyntheticSTT(stt.STT):
    def __init__(self, fail):
        super().__init__(capabilities=stt.STTCapabilities(streaming=True, interim_results=False))
        self.fail = fail
        self.calls = 0
        self.ready = asyncio.Event()

    def stream(self, *, conn_options, **kwargs):
        self.ready.set()
        return SyntheticSpeech(stt=self, conn_options=conn_options)

    async def _recognize_impl(self, buffer, **kwargs):
        self.calls += 1
        if self.fail:
            raise APIStatusError("synthetic STT failure", status_code=404)
        return stt.SpeechEvent(
            type=stt.SpeechEventType.FINAL_TRANSCRIPT,
            alternatives=[stt.SpeechData(language="en", text="synthetic backup")],
        )


class SyntheticSpeech(stt.RecognizeStream):
    async def _run(self):
        if self._stt.fail:
            raise APIStatusError("synthetic streaming STT setup failure", status_code=404)
        frames = [frame async for frame in self._input_ch if isinstance(frame, rtc.AudioFrame)]
        if frames:
            result = await self._stt._recognize_impl(frames)
            self._event_ch.send_nowait(result)


class SyntheticTTS(tts.TTS):
    def __init__(self, fail):
        super().__init__(capabilities=tts.TTSCapabilities(streaming=True),
                         sample_rate=16000, num_channels=1)
        self.fail = fail
        self.calls = 0

    def stream(self, *, conn_options):
        return SyntheticSynthesis(tts=self, conn_options=conn_options)

    def synthesize(self, text, *, conn_options):
        return SyntheticAudio(tts=self, input_text=text, conn_options=conn_options)


class SyntheticAudio(tts.ChunkedStream):
    async def _run(self, output_emitter):
        self._tts.calls += 1
        if self._tts.fail:
            raise APIStatusError("synthetic TTS failure", status_code=404)
        output_emitter.initialize(
            request_id="synthetic-backup", sample_rate=16000, num_channels=1,
            mime_type="audio/pcm", frame_size_ms=20,
        )
        output_emitter.push(b"\xe8\x03" * 320)


class SyntheticSynthesis(tts.SynthesizeStream):
    async def _run(self, output_emitter):
        text = "".join([token async for token in self._input_ch if isinstance(token, str)])
        if not text:
            return
        self._tts.calls += 1
        if self._tts.fail:
            raise APIStatusError("synthetic streaming TTS failure", status_code=404)
        output_emitter.initialize(
            request_id="synthetic-backup", sample_rate=16000, num_channels=1,
            mime_type="audio/pcm", frame_size_ms=20, stream=True,
        )
        output_emitter.start_segment(segment_id="synthetic")
        output_emitter.push(b"\xe8\x03" * 320)
        output_emitter.end_segment()


def fixture_models():
    return {
        "speech_to_text": (SyntheticSTT(True), SyntheticSTT(False)),
        "reasoning": (_FixtureModel("fail"), _FixtureModel("fallback")),
        "text_to_speech": (SyntheticTTS(True), SyntheticTTS(False)),
    }


@pytest.mark.asyncio
async def test_modular_candidate_must_opt_in_and_have_distinct_providers():
    models = fixture_models()
    with pytest.raises(ValueError, match="opt-in"):
        async with isolated_modular_session(**models):
            pytest.fail("disabled fixture constructed a session")
    models["speech_to_text"] = (models["speech_to_text"][0],) * 2
    with pytest.raises(ValueError, match="distinct"):
        async with isolated_modular_session(enabled=True, **models):
            pytest.fail("invalid fallback pair constructed a session")


@pytest.mark.asyncio
async def test_modular_native_adapters_fall_back_with_no_duplicate_output():
    models = fixture_models()
    connection = APIConnectOptions(max_retry=0, timeout=1.0)
    async with isolated_modular_session(enabled=True, **models) as session:
        frame = rtc.AudioFrame.create(16000, 1, 320)
        recognized = await session.stt.recognize(frame, conn_options=connection)
        assert recognized.alternatives[0].text == "synthetic backup"
        async with session.tts.synthesize("synthetic", conn_options=connection) as stream:
            audio = [event.frame async for event in stream]
        # LiveKit may surround the clip with silence; count actual fixture samples.
        assert sum(list(frame.data).count(1000) for frame in audio) == 320
        # SDK background recovery probes may call the failed primary again.
        assert models["speech_to_text"][1].calls == 1
        assert models["text_to_speech"][1].calls == 1


@pytest.mark.asyncio
async def test_turn_options_are_opt_in_and_passed_to_sdk():
    models = fixture_models()
    with pytest.raises(ValueError, match="requires preemptive"):
        async with isolated_modular_session(enabled=True, preemptive_tts=True, **models):
            pytest.fail("preemptive TTS used without LLM preemption")
    with patch.object(AgentSession, "__init__", autospec=True, side_effect=AgentSession.__init__) as start:
        async with isolated_modular_session(
            enabled=True, turn_detection="vad", voice_activity=Mock(spec=vad.VAD),
            preemptive_llm=True, **models,
        ):
            options = start.call_args.kwargs["turn_handling"]
            assert options["turn_detection"] == "vad"
            assert options["preemptive_generation"] == {
                "enabled": True, "preemptive_tts": False, "max_retries": 1,
            }


@pytest.mark.asyncio
async def test_modular_streaming_adapters_fail_over():
    models = fixture_models()
    connection = APIConnectOptions(max_retry=0, timeout=1.0)
    async with isolated_modular_session(enabled=True, **models) as session:
        async with session.stt.stream(conn_options=connection) as stream:
            # The SDK routes subsequent frames to the backup; this does not
            # assert that the failed provider's earlier frames are replayed.
            await asyncio.wait_for(models["speech_to_text"][1].ready.wait(), timeout=1.0)
            stream.push_frame(rtc.AudioFrame.create(16000, 1, 320))
            stream.end_input()
            transcripts = [event.alternatives[0].text async for event in stream
                           if event.type == stt.SpeechEventType.FINAL_TRANSCRIPT]
        assert transcripts == ["synthetic backup"]

        async with session.tts.stream(conn_options=connection) as stream:
            stream.push_text("synthetic")
            stream.end_input()
            audio = [event.frame async for event in stream]
        assert sum(list(frame.data).count(1000) for frame in audio) == 320


@pytest.mark.asyncio
async def test_isolated_session_start_forces_recording_off():
    async with isolated_modular_session(enabled=True, **fixture_models()) as session:
        with patch.object(AgentSession, "start", new_callable=AsyncMock) as start:
            with pytest.raises(ValueError, match="forbids recording"):
                await session.start(agent=Mock(), record=True)
            start.assert_not_awaited()
            await session.start(agent=Mock())
            assert start.await_args.kwargs["record"] is False
