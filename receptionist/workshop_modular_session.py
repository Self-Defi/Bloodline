"""Native adapter assembly for an explicitly enabled, isolated Jackie experiment.

The active call handler does not import this module. The caller constructs and
owns all provider clients and is responsible for providing a synthetic test
room. This factory does not create rooms or I/O. Session start pins recording off.
"""

from contextlib import AsyncExitStack, asynccontextmanager
from typing import AsyncIterator

from livekit.agents import AgentSession, llm, stt, tts, vad
from livekit.agents.voice.turn import TurnDetectionMode, TurnHandlingOptions


class _RecordingDisabledSession(AgentSession):
    async def start(self, *args, **kwargs):
        if "record" in kwargs and kwargs["record"] is not False:
            raise ValueError("The isolated workshop session forbids recording")
        return await super().start(*args, **{**kwargs, "record": False})


@asynccontextmanager
async def isolated_modular_session(
    *,
    enabled: bool = False,
    speech_to_text: tuple[stt.STT, stt.STT],
    reasoning: tuple[llm.LLM, llm.LLM],
    text_to_speech: tuple[tts.TTS, tts.TTS],
    voice_activity: vad.VAD | None = None,
    turn_detection: TurnDetectionMode | None = None,
    preemptive_llm: bool = False,
    preemptive_tts: bool = False,
) -> AsyncIterator[AgentSession]:
    if enabled is not True:
        raise ValueError("Isolated modular session requires explicit opt-in")
    if turn_detection == "vad" and voice_activity is None:
        raise ValueError("VAD turn detection requires a VAD client")
    if preemptive_tts and not preemptive_llm:
        raise ValueError("Preemptive TTS requires preemptive LLM")
    for name, pair in (
        ("STT", speech_to_text), ("LLM", reasoning), ("TTS", text_to_speech)
    ):
        if len(pair) != 2 or pair[0] is pair[1]:
            raise ValueError(f"{name} requires distinct primary and backup providers")
    if not all(p.capabilities.streaming for p in (*speech_to_text, *text_to_speech)):
        raise ValueError("Isolated candidate requires streaming STT and TTS clients")
    if text_to_speech[0].num_channels != text_to_speech[1].num_channels:
        raise ValueError("TTS channels must agree")

    options: TurnHandlingOptions = {
        "preemptive_generation": {
            "enabled": preemptive_llm, "preemptive_tts": preemptive_tts,
            "max_retries": 1,
        },
    }
    if turn_detection is not None:
        options["turn_detection"] = turn_detection

    async with AsyncExitStack() as cleanup:
        stt_adapter = stt.FallbackAdapter(
            list(speech_to_text), attempt_timeout=3.0, max_retry_per_stt=0
        )
        cleanup.push_async_callback(stt_adapter.aclose)
        llm_adapter = llm.FallbackAdapter(
            list(reasoning), attempt_timeout=3.0, max_retry_per_llm=0,
            retry_on_chunk_sent=False,
        )
        cleanup.push_async_callback(llm_adapter.aclose)
        tts_adapter = tts.FallbackAdapter(list(text_to_speech), max_retry_per_tts=0)
        cleanup.push_async_callback(tts_adapter.aclose)
        session = _RecordingDisabledSession(
            stt=stt_adapter, llm=llm_adapter, tts=tts_adapter, vad=voice_activity,
            turn_handling=options,
        )
        cleanup.push_async_callback(session.aclose)
        yield session
