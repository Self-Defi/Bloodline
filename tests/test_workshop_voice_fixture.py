"""Offline native SDK fallback acceptance for the isolated workshop bench."""

import pytest

from receptionist.workshop_voice_fixture import report, run_fixture


@pytest.mark.asyncio
async def test_fixture_invalid_model_fails_over_before_output():
    sample = await run_fixture("fail")
    assert sample["chunks"] == ["fallback"]
    assert sample["error"] is None


@pytest.mark.asyncio
async def test_fixture_partial_output_is_not_replayed_by_fallback():
    sample = await run_fixture("partial")
    assert sample["chunks"] == ["partial"]
    assert sample["error"] == "APIStatusError"


@pytest.mark.asyncio
async def test_fixture_report_distinguishes_synthetic_from_voice_latency():
    result = await report(2)
    assert result["kind"] == "synthetic-llm-adapter-only"
    for item in result["cases"].values():
        assert item["n"] == 2
        assert 0 <= item["first_fixture_chunk_ms_p50"] <= item["first_fixture_chunk_ms_p95"]
