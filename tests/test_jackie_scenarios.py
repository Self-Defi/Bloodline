"""Credential-free Jackie runtime contracts against the checked-in audit baseline."""
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from receptionist.agent import Receptionist, _is_final_user_transcript, _terminate_room
from receptionist.config import load_config


CONFIG = "config/businesses/bloodline-hauling.yaml"


def jackie(*, fails=False, has_route=False):
    config = load_config(CONFIG)
    # This fake route only exercises alternate wording; there is no SIP client.
    if has_route:
        config = config.model_copy(update={"routing": [object()]})
    return SimpleNamespace(
        config=config,
        lifecycle=SimpleNamespace(
            metadata=SimpleNamespace(call_id="synthetic-call"),
            enqueue_message_email=Mock(),
            record_message_taken=Mock(),
            record_faq_answered=Mock(),
        ),
        session=SimpleNamespace(generate_reply=AsyncMock()),
        _dispatcher=SimpleNamespace(dispatch_message=AsyncMock(
            side_effect=OSError("synthetic-sensitive-marker") if fails else None
        )),
    )


@pytest.mark.asyncio
async def test_one_branded_opening_request_without_recording():
    agent = jackie()
    await Receptionist.on_enter(agent)
    agent.session.generate_reply.assert_awaited_once()
    instructions = agent.session.generate_reply.await_args.kwargs["instructions"]
    assert instructions.splitlines()[-1] == agent.config.greeting
    assert "bloodline hauling" in instructions.lower()


@pytest.mark.asyncio
async def test_service_and_pricing_read_from_config():
    agent = jackie()
    services = await Receptionist.lookup_faq(agent, None, "What services do you provide?")
    pricing = await Receptionist.lookup_faq(agent, None, "How much does removal cost?")
    unknown = await Receptionist.lookup_faq(agent, None, "Can you repair an elevator?")
    assert "junk removal" in services.lower()
    assert "team can confirm" in services.lower()
    assert "estimate" in pricing.lower() and "$" not in pricing
    assert "no exact faq match" in unknown.lower()


@pytest.mark.asyncio
async def test_callback_success_dispatches_exact_synthetic_fields():
    agent = jackie()
    reply = await Receptionist.take_message(
        agent, None, "Casey Demo", "Synthetic sofa pickup", "719-555-0100",
    )
    assert "message saved" in reply.lower()
    agent._dispatcher.dispatch_message.assert_awaited_once()
    dispatched = agent._dispatcher.dispatch_message.await_args.args[0]
    assert (dispatched.caller_name, dispatched.message, dispatched.callback_number) == (
        "Casey Demo", "Synthetic sofa pickup", "719-555-0100",
    )
    agent.lifecycle.record_message_taken.assert_called_once()


@pytest.mark.asyncio
async def test_callback_failure_does_not_offer_impossible_transfer_or_log_payload(caplog):
    agent = jackie(fails=True)
    reply = await Receptionist.take_message(
        agent, None, "Casey Demo", "Synthetic sofa pickup", "719-555-0100",
    )
    assert "couldn't save" in reply.lower()
    assert "transfer" not in reply.lower()
    assert "synthetic-sensitive-marker" not in caplog.text
    assert any(getattr(r, "error_type", "") == "OSError" for r in caplog.records)
    agent.lifecycle.record_message_taken.assert_not_called()
    agent.lifecycle.enqueue_message_email.assert_not_called()


@pytest.mark.asyncio
async def test_routed_tenant_keeps_transfer_option_after_save_failure():
    agent = jackie(fails=True, has_route=True)
    reply = await Receptionist.take_message(
        agent, None, "Casey Demo", "Synthetic sofa pickup", "719-555-0100",
    )
    assert "transfer you to someone instead" in reply.lower()
    agent.lifecycle.record_message_taken.assert_not_called()


def test_partial_or_whitespace_transcript_is_not_a_final_caller_turn():
    assert not _is_final_user_transcript(SimpleNamespace(is_final=False, transcript="sofa"))
    assert not _is_final_user_transcript(SimpleNamespace(is_final=True, transcript="   "))
    assert _is_final_user_transcript(SimpleNamespace(is_final=True, transcript="sofa"))


@pytest.mark.asyncio
async def test_disconnect_failure_falls_back_to_room_close():
    room = SimpleNamespace(
        remove_participant=AsyncMock(side_effect=TimeoutError("synthetic")),
        delete_room=AsyncMock(),
    )
    ctx = SimpleNamespace(api=SimpleNamespace(room=room))
    await _terminate_room(ctx, "synthetic-caller", "synthetic-room", call_id="synthetic-call")
    room.remove_participant.assert_awaited_once()
    room.delete_room.assert_awaited_once()
    assert room.delete_room.await_args.args[0].room == "synthetic-room"
