"""Drive Jackie's registered call handler with in-memory room and provider boundaries."""
import asyncio
from collections import defaultdict
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from receptionist import agent


@pytest.mark.asyncio
async def test_interrupted_turn_recovery_and_disconnect(monkeypatch):
    handlers = defaultdict(list)
    room_handlers = {}
    room = SimpleNamespace(name="synthetic-room", remote_participants={}, on=room_handlers.__setitem__)
    ctx = SimpleNamespace(room=room, job=SimpleNamespace(metadata='{"config":"bloodline-hauling"}'))
    session = Mock()
    session.on.side_effect = lambda event, fn: handlers[event].append(fn)
    session.generate_reply = AsyncMock()
    session.start = AsyncMock()
    agent_lifecycle_set_phone = agent.CallLifecycle.set_caller_phone
    lifecycle = Mock(spec=agent.CallLifecycle)
    lifecycle.metadata = SimpleNamespace(call_id=room.name, caller_phone=None)
    lifecycle.set_caller_phone.side_effect = lambda phone: agent_lifecycle_set_phone(lifecycle, phone)
    dispatcher = Mock(dispatch_message=AsyncMock())
    # Replace outbound clients and persistence before constructing the receptionist.
    monkeypatch.setattr(agent, "CallLifecycle", Mock(return_value=lifecycle))
    monkeypatch.setattr(agent, "Dispatcher", Mock(return_value=dispatcher))
    calendar = AsyncMock()
    monkeypatch.setattr(agent.Receptionist, "_get_calendar_client_async", calendar)
    monkeypatch.setattr(agent, "resolve_voice_bearer_async", AsyncMock(return_value=None))
    monkeypatch.setattr(agent.openai.realtime, "RealtimeModel", Mock())
    monkeypatch.setattr(agent, "AgentSession", Mock(return_value=session))
    monkeypatch.setattr(agent.Agent, "session", property(lambda self: session))
    monkeypatch.setattr(agent.Receptionist, "update_tools", AsyncMock())
    monkeypatch.setattr(agent, "_start_generation_watchdog_once", Mock())
    monkeypatch.setattr(agent, "_trace_stage", Mock())

    await agent.handle_call(ctx)
    assert session.start.await_args.kwargs["record"] is False
    receptionist = session.start.await_args.kwargs["agent"]
    await receptionist.on_enter()
    assert receptionist.config.greeting in session.generate_reply.await_args.kwargs["instructions"]
    session.generate_reply = Mock()  # synchronous SDK speech-handle factory during recovery

    participant = SimpleNamespace(identity="synthetic-participant", kind=0, attributes={})
    room_handlers["participant_connected"](participant)
    participant.attributes["sip.phoneNumber"] = "+17195550100"
    room_handlers["participant_attributes_changed"](participant.attributes, participant)
    # A reconnect can publish another identity candidate for the same call.
    participant.attributes["sip.phoneNumber"] = "+17195550101"
    room_handlers["participant_connected"](participant)
    assert lifecycle.metadata.caller_phone == "+17195550100"

    def emit(event, **fields):
        for callback in handlers[event]:
            callback(SimpleNamespace(**fields))

    emit("user_input_transcribed", is_final=False, transcript="synthetic partial")
    assert not receptionist._current_turn_has_user_input
    emit("user_input_transcribed", is_final=True, transcript="synthetic correction")
    assert receptionist._current_turn_has_user_input
    error = SimpleNamespace(recoverable=True, error="active response")
    emit("error", error=error)
    emit("error", error=error)
    await asyncio.gather(*agent._BACKGROUND_TASKS)
    session.say.assert_called_once_with("One moment.", add_to_chat_ctx=False)
    session.generate_reply.assert_called_once_with()

    price = await receptionist.lookup_faq(None, "How much does removal cost?")
    assert "estimate" in price.lower() and "$" not in price
    await receptionist.take_message(None, "Demo Caller", "Synthetic callback", "719-555-0100")
    dispatcher.dispatch_message.assert_awaited_once()
    lifecycle.record_message_taken.assert_called_once()
    calendar.assert_not_awaited()

    # Configuration with no durable channel must not claim to have saved it.
    receptionist.config.messages.channels = []
    dispatcher.dispatch_message.reset_mock()
    assert "couldn't save" in await receptionist.take_message(
        None, "Demo Caller", "Synthetic callback", "719-555-0100"
    )
    dispatcher.dispatch_message.assert_not_awaited()
    lifecycle.record_message_taken.assert_called_once()

    emit("close")
    emit("close")
    await asyncio.gather(*agent._BACKGROUND_TASKS)
    lifecycle.on_call_ended.assert_awaited_once()
