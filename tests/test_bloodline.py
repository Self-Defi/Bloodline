"""Offline Bloodline configuration and prompt acceptance checks."""
from pathlib import Path

from receptionist.config import load_config
from receptionist.prompts import build_system_prompt

PATH = Path("config/businesses/bloodline-hauling.yaml")


def test_bloodline_config_loads():
    config = load_config(PATH)
    assert config.business.name == "Bloodline Hauling Co."
    assert config.business.timezone == "America/Denver"
    assert config.agent.mode == "receptionist"
    assert config.voice.auth.type == "api_key"
    assert config.routing == []
    assert config.calendar is None
    assert config.recording is None


def test_bloodline_hours():
    config = load_config(PATH)
    for day in ("monday", "tuesday", "wednesday", "thursday", "friday"):
        hours = getattr(config.hours, day)
        assert hours.open == "09:00"
        assert hours.close == "18:00"
    assert config.hours.saturday is None
    assert config.hours.sunday is None


def test_bloodline_conversation_guardrails():
    config = load_config(PATH)
    prompt = build_system_prompt(config).lower()
    assert "preferred pickup date and time" in prompt
    assert "sms follow-up" in prompt
    assert "never claim an appointment was booked" in prompt
    assert "business hours" in prompt
    assert "09:00 - 18:00" in prompt
    assert "saturday: closed" in prompt
    assert "no routing configured" in prompt


def test_bloodline_greeting_and_no_transfer_contract():
    config = load_config(PATH)
    assert "bloodline hauling" in config.greeting.lower()
    prompt = build_system_prompt(config).lower()
    assert "live transfers are unavailable" in prompt
    assert "offer a callback" in prompt
    assert "never invent" in prompt
    assert "do not give binding quotes" in prompt
    assert "use the transfer_call tool" not in prompt


def test_quick_intake_order_and_optional_details():
    prompt = " ".join(build_system_prompt(load_config(PATH)).lower().split())
    steps = [
        "name and callback number?",
        "inside or outside?",
        "anything in the crew's way?",
        "pickup address, including city?",
        "may bloodline text you",
        "immediately call take_message",
    ]
    positions = [prompt.index(step) for step in steps]
    assert positions == sorted(positions)
    assert "skip every detail already given" in prompt
    assert "do not ask for these on routine calls" in prompt
    assert "repeat key details for confirmation" not in prompt


def test_quick_intake_consent_and_close():
    prompt = " ".join(build_system_prompt(load_config(PATH)).lower().split())
    assert "photo interest alone is not consent" in prompt
    assert "sms status (yes/no/unknown)" in prompt
    assert "do not promise a confirmation text" in prompt
    assert "only goodbye" in prompt
    assert "on failure tell them it could not be saved" in prompt
