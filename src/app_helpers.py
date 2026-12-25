"""Helpers for app.py: one chat turn and the small notes about tool calls.

app.py only builds the page and connects the buttons. The work behind them is here,
and it does not need Gradio, so I can test it without opening the app.
"""

import json

import httpx
import openai

from src.config import PROVIDERS
from src.llm import add_to_history, get_client, stream_answer
from src.prompts import DEMOAIR_POLICIES
from src.tools import ORIGINAL_DATA

# Clickable questions under the chat. Each one shows a different thing the assistant does.
EXAMPLE_QUESTIONS = [
    "Is DA410 on time?",
    "What happened to flight DA411?",
    "How much baggage can I take on an international economy flight?",
    "Show my booking DA7K2M, last name Sharma",
    "Which window seats are free in economy on DA410?",
    "I want to change my seat. Booking DA7K2M, last name Sharma",
]


def provider_choices():
    """(shown name, provider key) pairs for the dropdown."""
    return [
        (s["label"] if s["verified"] else f"{s['label']} - not tested", name)
        for name, s in PROVIDERS.items()
    ]


ABOUT_TEXT = """
**DemoAir** is an airline I made up for this project. The assistant answers passenger questions
about baggage, check-in, flight status, bookings and seats.

- **All data is synthetic.** The flights, people, bookings and prices are invented. Times are
  local and stand for "today", and prices are in INR.
- **Where answers come from:** flight, seat and booking details come from four tools that read
  the data shown here. Baggage, check-in and other rules come from the policy text given to
  the model.
- **Changes:** a seat change only edits the data in memory, until you press **Reset demo data**
  or the app restarts.
- **Models can make mistakes,** so compare an answer with these tables if it looks odd.
"""


def table(headers, rows):
    """A Markdown table."""
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(str(value) for value in row) + " |" for row in rows]
    return "\n".join(lines)


def demo_data_sections():
    """(tab title, Markdown text) pairs that explain the made-up data to a visitor.

    Everything comes from the JSON file and the prompt, so it cannot get out of step with them.
    The values are the ones at the start, before any seat change.
    """
    bookings = table(
        ["Reference", "First name", "Last name", "Flight", "Cabin", "Seat", "Checked bags", "Status"],
        [[b["booking_ref"], b["first_name"], b["last_name"], b["flight_number"], b["cabin_class"],
          b["seat"], b["checked_bags"], b["status"]] for b in ORIGINAL_DATA["bookings"]],
    )
    flights = table(
        ["Flight", "From", "To", "Departs", "Expected", "Arrives", "Terminal", "Gate", "Status"],
        [[f["flight_number"], f["from"], f["to"], f["scheduled_departure"],
          f["estimated_departure"] or "-", f["scheduled_arrival"], f["terminal"], f["gate"] or "-",
          f["status"]] for f in ORIGINAL_DATA["flights"]],
    )
    seats = table(
        ["Flight", "Free economy seats", "Free business seats"],
        [[number, ", ".join(free["economy"]) or "none", ", ".join(free["business"]) or "none"]
         for number, free in ORIGINAL_DATA["available_seats"].items()],
    )
    layout = "\n".join(f"- **{cabin.title()}:** {text}"
                       for cabin, text in ORIGINAL_DATA["seat_layout"].items())
    return [
        ("About", ABOUT_TEXT),
        ("Bookings", "To open a booking the assistant needs the reference and the last name.\n\n" + bookings),
        ("Flights", flights),
        ("Seats", layout + "\n\n" + seats),
        ("Policies", DEMOAIR_POLICIES),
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


def error_message(error, provider, model):
    """A friendly sentence for something that went wrong while answering.

    The text of an API error is never shown or printed, because it can contain
    parts of the API key.
    """
    label = PROVIDERS[provider]["label"]
    key_name = PROVIDERS[provider]["env_key"]

    if isinstance(error, (openai.APIConnectionError, httpx.TransportError)):
        if provider == "ollama":
            return "I can't reach Ollama. Start it with `ollama serve`, then send your message again."
        return f"I can't reach {label}. Please check your internet connection and try again."
    if isinstance(error, (openai.AuthenticationError, openai.PermissionDeniedError)):
        return (f"{label} did not accept the API key. Check the key in the sidebar, "
                f"or {key_name or 'your settings'} in .env.")
    if isinstance(error, openai.NotFoundError):
        if provider == "ollama":
            return f"Ollama does not have the model `{model}`. Download it with `ollama pull {model}`."
        return f"{label} does not know the model `{model}`. Check the model name in the sidebar."
    if isinstance(error, openai.RateLimitError):
        return f"{label} says there are too many requests or no credit left. Wait a moment or check your account."
    if isinstance(error, openai.BadRequestError):
        return f"{label} rejected the request. Check the model name and the API key."
    if isinstance(error, openai.InternalServerError):
        return f"{label} has a problem on its side. Please try again in a moment."
    return "Something went wrong. Please try again."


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

    model = (model or "").strip() or PROVIDERS[provider]["chat_model"]
    notes, bubble, reply = [], [], ""
    seat_change_started = False
    try:
        client = get_client(provider, (api_key or "").strip() or None)
        for kind, value in stream_answer(provider, client, text, history, model=model):
            if kind == "tool":
                seat_change_started = seat_change_started or value[0] == "request_seat_change"
                notes.append({"role": "assistant", "content": "",
                              "metadata": {"title": tool_note(*value), "status": "pending"}})
            else:
                for note in notes:
                    note["metadata"]["status"] = "done"
                reply = value
            bubble = [{"role": "assistant", "content": reply}] if reply else []
            yield chat + notes + bubble, history, ""
    except Exception as error:  # the app must show a message, whatever happens
        # get_client raises ValueError for a missing key, and that text is safe to show
        if isinstance(error, ValueError) and "API key" in str(error):
            message = str(error)
        else:
            message = error_message(error, provider, model)
        if seat_change_started:
            message += " A seat change may already have been made, so please check your booking."
        print(f"  [error] {provider}: {type(error).__name__}")  # the type only, no details
        for note in notes:
            note["metadata"]["status"] = "done"
        # The failed turn is not added to the history
        yield chat + notes + [{"role": "assistant", "content": f"⚠️ {message}"}], history, ""
        return

    history = list(history)
    add_to_history(history, text, reply)
    yield chat + notes + bubble, history, ""
