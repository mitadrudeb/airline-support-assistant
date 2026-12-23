"""Helpers for app.py: one chat turn and the small notes about tool calls.

app.py only builds the page and connects the buttons. The work behind them is here,
and it does not need Gradio, so I can test it without opening the app.
"""

import json

from src.config import PROVIDERS
from src.llm import add_to_history, get_client, stream_answer


def provider_choices():
    """(shown name, provider key) pairs for the dropdown."""
    return [
        (s["label"] if s["verified"] else f"{s['label']} - not tested", name)
        for name, s in PROVIDERS.items()
    ]


def tool_note(name, arguments):
    """A short sentence about a tool call, for example 'Looking up flight DA410...'."""
    try:
        args = json.loads(arguments or "{}")
        if name == "get_flight_status":
            return f"Looking up flight {args['flight_number']}..."
        if name == "check_seat_availability":
            return f"Checking free {args['cabin_class']} seats on {args['flight_number']}..."
        if name == "get_booking":
            return f"Looking up booking {args['booking_ref']}..."
        if name == "request_seat_change":
            return f"Changing the seat to {args['new_seat']} (demo)..."
    except (json.JSONDecodeError, KeyError, TypeError):
        pass  # the model sent broken arguments; the tool itself returns the error
    return "Checking DemoAir data..."


def chat_turn(text, chat, history, provider, model, api_key):
    """Answer one message and yield (chat, history, text box) while the answer grows.

    chat:    what the screen shows, including the tool notes
    history: what the model gets in later turns (only passenger and assistant text)
    """
    text = (text or "").strip()
    if not text:
        yield chat, history, ""
        return

    chat = chat + [{"role": "user", "content": text}]
    yield chat, history, ""  # show the message and empty the text box at once

    client = get_client(provider, (api_key or "").strip() or None)
    events = stream_answer(provider, client, text, history, model=(model or "").strip() or None)

    notes, reply = [], ""
    for kind, value in events:
        if kind == "tool":
            notes.append({"role": "assistant", "content": "",
                          "metadata": {"title": tool_note(*value), "status": "pending"}})
        else:
            for note in notes:
                note["metadata"]["status"] = "done"
            reply = value
        bubble = [{"role": "assistant", "content": reply}] if reply else []
        yield chat + notes + bubble, history, ""

    history = list(history)
    add_to_history(history, text, reply)
    yield chat + notes + bubble, history, ""
