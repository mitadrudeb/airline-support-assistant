"""Helpers for app.py: one typed or spoken chat turn and the small notes about tool calls.

app.py only builds the page and connects the buttons. The work behind them is here,
and it does not need Gradio, so I can test it without opening the app.
"""

import json
import os
from pathlib import Path

import httpx
import openai
from PIL import UnidentifiedImageError

from src.config import OPENAI_TRANSCRIBE_MODEL, PROVIDERS
from src.llm import add_to_history, get_client, stream_answer
from src.prompts import DEMOAIR_POLICIES
from src.speech import voice_message_text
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


SAMPLES_DIR = Path(__file__).resolve().parent.parent / "data" / "samples"

# (question, sample image). The images are the made-up ones in data/samples/.
IMAGE_EXAMPLES = [
    ("Which flight is on this boarding pass, and is it on time?", "boarding_pass_DA410.png"),
    ("When does my flight leave? This is my e-ticket.", "eticket_DA102.png"),
    ("Can you help me with this?", "receipt_unrelated.png"),
]


def text_examples():
    """The typed examples in the format of a text box that also takes files."""
    return [{"text": question, "files": []} for question in EXAMPLE_QUESTIONS]


def image_examples():
    return [{"text": question, "files": [str(SAMPLES_DIR / name)]} for question, name in IMAGE_EXAMPLES]


LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


def is_local_request(client_host, headers):
    """True only for a browser on the same computer as the app.

    Only then may the key from .env be used, so nobody else can spend my API credit.
    A share link or a proxy can also connect from 127.0.0.1, so I check the address
    in the browser too (the Host header) and refuse forwarded requests.
    """
    if os.getenv("SPACE_ID"):  # set on Hugging Face Spaces: visitors are never me
        return False
    if "x-forwarded-for" in headers or "x-forwarded-host" in headers:
        return False
    host = headers.get("host", "")
    # "127.0.0.1:7860" -> "127.0.0.1", "[::1]:7860" -> "::1"
    name = host[1:].split("]")[0] if host.startswith("[") else host.split(":")[0]
    return client_host in LOCAL_HOSTS and name in LOCAL_HOSTS


SPEECH_CHOICES = [("OpenAI", "openai"), ("Local Whisper (free, no key)", "local")]
VOICE_MARK = "[Voice message] "  # added by voice_message_text, the system prompt knows it


def voice_examples():
    return [[str(SAMPLES_DIR / name)] for name in ("voice_baggage_question.wav", "voice_booking_question.wav")]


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
- **Voice:** with "OpenAI" speech-to-text the recording is sent to OpenAI. "Local Whisper"
  transcribes it on the computer that runs the app.
- **Images:** an attached image is sent to the chosen model provider. Please use the sample
  images, not a real travel document.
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
        if name == "read_image":
            return "Reading the image..."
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


def error_message(error, provider, model, has_image=False):
    """A friendly sentence for something that went wrong while answering.

    The text of an API error is never shown or printed, because it can contain
    parts of the API key.
    """
    label = PROVIDERS[provider]["label"]
    key_name = PROVIDERS[provider]["env_key"]

    if isinstance(error, UnidentifiedImageError):
        return "I couldn't open that file as an image. Please try a PNG or JPG."
    if isinstance(error, (openai.APIConnectionError, httpx.TransportError)):
        if provider == "ollama":
            return "I can't reach Ollama. Start it with `ollama serve`, then send your message again."
        return f"I can't reach {label}. Please check your internet connection and try again."
    if isinstance(error, (openai.AuthenticationError, openai.PermissionDeniedError)):
        return (f"{label} did not accept the API key. Check the key in the sidebar, "
                f"or {key_name or 'your settings'} in .env.")
    if isinstance(error, openai.NotFoundError):
        if provider == "ollama":
            # With an image a second model is used, and that can be the missing one.
            # The error text is only searched for its name, never shown.
            vision_model = PROVIDERS[provider]["vision_model"]
            if has_image and vision_model in str(error):
                model = vision_model
            return f"Ollama does not have the model `{model}`. Download it with `ollama pull {model}`."
        return f"{label} does not know the model `{model}`. Check the model name in the sidebar."
    if isinstance(error, openai.RateLimitError):
        return f"{label} says there are too many requests or no credit left. Wait a moment or check your account."
    if isinstance(error, openai.BadRequestError):
        return f"{label} rejected the request. Check the model name and the API key."
    if isinstance(error, openai.InternalServerError):
        return f"{label} has a problem on its side. Please try again in a moment."
    return "Something went wrong. Please try again."


def chat_turn(user_input, chat, history, provider, model, api_key, allow_env_key=False):
    """Answer one message and yield (chat, history, input box) while the answer grows.

    user_input: {"text": ..., "files": [image paths]} from the input box
    chat:    what the screen shows, including the tool notes
    history: what the model gets in later turns (only passenger and assistant text)
    allow_env_key: may the key from .env be used? (only for a browser on this computer)
    """
    text = ((user_input or {}).get("text") or "").strip()
    images = (user_input or {}).get("files") or []
    empty = {"text": "", "files": []}
    if not text and not images:
        yield chat, history, empty
        return

    chat = chat + [{"role": "user", "content": {"path": path}} for path in images]
    if text:
        shown = "🎤 " + text.removeprefix(VOICE_MARK) if text.startswith(VOICE_MARK) else text
        chat = chat + [{"role": "user", "content": shown}]
    yield chat, history, empty  # show the message and empty the input box at once

    api_key = (api_key or "").strip()
    if PROVIDERS[provider]["env_key"] and not api_key and not allow_env_key:
        note = f"⚠️ Please paste your own {PROVIDERS[provider]['label']} API key in the sidebar."
        yield chat + [{"role": "assistant", "content": note}], history, empty
        return

    model = (model or "").strip() or PROVIDERS[provider]["chat_model"]
    notes, bubble, reply = [], [], ""
    seat_change_started = False
    try:
        client = get_client(provider, api_key or None)
        for kind, value in stream_answer(provider, client, text, history,
                                         image_paths=images or None, model=model):
            if kind == "tool":
                seat_change_started = seat_change_started or value[0] == "request_seat_change"
                notes.append({"role": "assistant", "content": "",
                              "metadata": {"title": tool_note(*value), "status": "pending"}})
            else:
                for note in notes:
                    note["metadata"]["status"] = "done"
                reply = value
            bubble = [{"role": "assistant", "content": reply}] if reply else []
            yield chat + notes + bubble, history, empty
    except Exception as error:  # the app must show a message, whatever happens
        # get_client raises ValueError for a missing key, and that text is safe to show
        if isinstance(error, ValueError) and "API key" in str(error):
            message = str(error)
        else:
            message = error_message(error, provider, model, bool(images))
        if seat_change_started:
            message += " A seat change may already have been made, so please check your booking."
        print(f"  [error] {provider}: {type(error).__name__}")  # the type only, no details
        for note in notes:
            note["metadata"]["status"] = "done"
        # The failed turn is not added to the history
        yield chat + notes + [{"role": "assistant", "content": f"⚠️ {message}"}], history, empty
        return

    history = list(history)
    add_to_history(history, text, reply, images or None)
    yield chat + notes + bubble, history, empty


def speech_error_message(error, backend):
    """A friendly sentence for something that went wrong while transcribing."""
    if backend == "openai":
        if isinstance(error, ValueError):  # missing key, or an audio file that is too big
            return f"{error} You can also choose Local Whisper in the sidebar."
        return error_message(error, "openai", OPENAI_TRANSCRIBE_MODEL)
    if isinstance(error, ImportError):
        return "Local Whisper is not installed. Run `uv sync --extra local`, then restart the app."
    if "ffmpeg" in str(error):
        return "Local Whisper needs ffmpeg to read the audio. Please install ffmpeg."
    return "Local Whisper could not transcribe this recording. Please try again or type your question."


def voice_turn(audio_path, chat, history, provider, model, api_key, backend, allow_env_key=False):
    """Transcribe one recording, then handle the text like a typed message.

    Yields (chat, history).
    """
    def say(text):
        return chat + [{"role": "assistant", "content": f"⚠️ {text}"}], history

    client = None
    if backend == "openai":
        # A pasted key belongs to the chosen chat provider, so it is only used here
        # when that provider is OpenAI too.
        key = (api_key or "").strip() if provider == "openai" else ""
        if not key and not allow_env_key:
            yield say("Voice with OpenAI needs your own OpenAI key (choose provider OpenAI and "
                      "paste it). Or choose Local Whisper in the sidebar.")
            return

    yield chat + [{"role": "assistant", "content": "",
                   "metadata": {"title": "Transcribing your voice message...", "status": "pending"}}], history
    try:
        if backend == "openai":
            client = get_client("openai", key or None)
        text = voice_message_text(client, audio_path, backend=backend)
    except Exception as error:
        print(f"  [error] speech ({backend}): {type(error).__name__}")
        yield say(speech_error_message(error, backend))
        return

    if not text.removeprefix(VOICE_MARK.strip()).strip():
        yield say("I didn't hear any words. Please record again.")
        return

    for new_chat, new_history, _ in chat_turn({"text": text, "files": []}, chat, history,
                                             provider, model, api_key, allow_env_key):
        yield new_chat, new_history
