"""Isolated native LLM fallback check; no credentials, jobs, SIP or providers."""

from __future__ import annotations

import argparse
import asyncio
import json
from math import ceil
from time import perf_counter

from livekit.agents import APIConnectOptions, APIStatusError, llm


class _FixtureStream(llm.LLMStream):
    async def _run(self) -> None:
        mode = self._llm.mode
        if mode != "fail":
            self._event_ch.send_nowait(
                llm.ChatChunk(id="fixture", delta=llm.ChoiceDelta(content=mode))
            )
        if mode in ("fail", "partial"):
            raise APIStatusError("synthetic invalid model", status_code=404)


class _FixtureModel(llm.LLM):
    def __init__(self, mode: str) -> None:
        super().__init__()
        self.mode = mode

    def chat(self, *, chat_ctx, tools=None, conn_options, **kwargs):
        return _FixtureStream(
            self, chat_ctx=chat_ctx, tools=tools or [], conn_options=conn_options,
        )


async def run_fixture(mode: str) -> dict:
    """Run one SDK adapter call with fake providers; time adapter output only."""
    adapter = llm.FallbackAdapter(
        [_FixtureModel(mode), _FixtureModel("fallback")],
        max_retry_per_llm=0, retry_on_chunk_sent=False,
    )
    chunks = []
    first_ms = None
    error = None
    try:
        mark = perf_counter()
        async with adapter.chat(
            chat_ctx=llm.ChatContext.empty(),
            conn_options=APIConnectOptions(max_retry=0),
        ) as stream:
            async for chunk in stream:
                if chunk.delta is not None and chunk.delta.content:
                    if first_ms is None:
                        first_ms = (perf_counter() - mark) * 1000
                    chunks.append(chunk.delta.content)
    except APIStatusError as exc:
        error = type(exc).__name__
    finally:
        await adapter.aclose()
    return {"chunks": chunks, "first_chunk_ms": first_ms, "error": error}


async def report(repeats: int) -> dict:
    cases = {}
    for mode, expected in (
        ("primary", ["primary"]), ("fail", ["fallback"]), ("partial", ["partial"])
    ):
        samples = [await run_fixture(mode) for _ in range(repeats)]
        for sample in samples:
            if sample["chunks"] != expected or bool(sample["error"]) != (mode == "partial"):
                raise RuntimeError(f"Native fallback safety check failed: {mode}")
        times = sorted(sample["first_chunk_ms"] for sample in samples)
        cases[mode] = {
            "n": repeats,
            "first_fixture_chunk_ms_p50": round(times[ceil(repeats * 0.50) - 1], 3),
            "first_fixture_chunk_ms_p95": round(times[ceil(repeats * 0.95) - 1], 3),
        }
    return {"kind": "synthetic-llm-adapter-only", "cases": cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, choices=range(1, 51), default=10)
    args = parser.parse_args()
    print(json.dumps(asyncio.run(report(args.repeats)), indent=2))
