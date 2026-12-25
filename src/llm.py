"""The chat function of the assistant: history, images and the tool-calling loop.

The loop is the one from notebook 02. The passenger message can contain images, and the
client and model are parameters, so the same loop works for every provider in src/config.py.
"""

import json
import os
import re
from pathlib import Path
from types import SimpleNamespace

from openai import OpenAI

from src.config import get_provider
from src.prompts import SYSTEM_PROMPT
from src.tools import TOOLS, run_tool
from src.vision import image_to_data_url, read_image_text

MAX_TOOL_ROUNDS = 5
MAX_HISTORY_MESSAGES = 20  # 10 passenger messages + 10 replies


def get_client(provider, api_key=None):
    """Create an OpenAI client that points to the chosen provider.

    The key comes from api_key (for example pasted in the app) or else from the
    environment variable in .env. Ollama runs locally and needs no key.
    """
    settings = get_provider(provider)

    if provider == "ollama":
        base_url = os.getenv("OLLAMA_BASE_URL") or settings["base_url"]
        # The client needs some key, Ollama ignores it
        return OpenAI(base_url=base_url, api_key="ollama")

    key = api_key or os.getenv(settings["env_key"])
    if not key:
        raise ValueError(f"No API key for {settings['label']}. Set {settings['env_key']} in .env or paste a key.")
    return OpenAI(base_url=settings["base_url"], api_key=key)


def trim_history(history, max_messages=MAX_HISTORY_MESSAGES):
    """Keep only the most recent messages (same idea as in notebook 01)."""
    return history[-max_messages:]


def build_user_content(text, image_paths=None):
    """Build the content of the user message.

    Without images this is just the text. With images it is a list of parts:
    one text part and one image part per image.
    """
    if not image_paths:
        return text
    parts = [{"type": "text", "text": text or "Please look at the attached image."}]
    for image_path in image_paths:
        parts.append({"type": "image_url", "image_url": {"url": image_to_data_url(image_path)}})
    return parts


def history_text(text, image_paths=None):
    """The text that is saved in the history for a passenger message.

    The image itself is not saved, only a note that it was attached. Sending the base64
    image again with every turn would make each request much larger.
    """
    if not image_paths:
        return text
    names = ", ".join(Path(p).name if not hasattr(p, "size") else "image" for p in image_paths)
    return f"{text}\n[Passenger attached an image: {names}]"


def add_to_history(history, text, reply, image_paths=None):
    """Save one finished turn (passenger message and assistant reply) in the history."""
    history.append({"role": "user", "content": history_text(text, image_paths)})
    history.append({"role": "assistant", "content": reply})


def strip_thinking(reply):
    """Remove the reasoning text that some models write into the reply.

    Handles a full <think>...</think> block, the case where only the closing tag arrives
    because the model's chat template adds the opening tag itself, and a block that was
    never closed (for example a reply that was cut off while still thinking).
    """
    text = re.sub(r"<think>.*?</think>", "", reply or "", flags=re.DOTALL)
    return text.split("</think>")[-1].split("<think>")[0].strip()


def visible_text(raw):
    """The part of a half-finished reply that the passenger may see.

    While a reply is streaming, a <think> block can be only partly there, or even a tag
    itself can be cut in the middle ("<thi"). All of that is held back.
    """
    text = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL)
    text = text.split("</think>")[-1]  # closing tag only (see strip_thinking)
    text = text.split("<think>")[0]    # a block that is still open
    for tag in ("<think>", "</think>"):
        for length in range(len(tag) - 1, 0, -1):
            if text.endswith(tag[:length]):
                text = text[:-length]
                break
    return text.strip()


def add_tool_call_piece(calls, piece):
    """Put one streamed piece of a tool call into the list of calls.

    A streamed tool call arrives in parts: first the id and the name, then the arguments
    bit by bit. "index" says which call a part belongs to. A new id always starts a new
    call, because not every server numbers parallel calls correctly.
    """
    call = next((c for c in reversed(calls) if c["index"] == piece.index), None)
    if call is None or (piece.id and call["id"] and piece.id != call["id"]):
        call = {"index": piece.index, "id": "", "name": "", "arguments": ""}
        calls.append(call)
    call["id"] = piece.id or call["id"]
    if piece.function:
        call["name"] = piece.function.name or call["name"]
        call["arguments"] += piece.function.arguments or ""


def booking_refs(text):
    """Find words that look like a booking reference: 6 characters, letters and digits mixed."""
    words = re.findall(r"\b[A-Z0-9]{6}\b", (text or "").upper())
    return {w for w in words if any(c.isalpha() for c in w) and any(c.isdigit() for c in w)}


def stream_chat_with_tools(client, model, text, history, image_paths=None, extra_params=None,
                           system_prompt=SYSTEM_PROMPT, tools=TOOLS, verbose=True, hold_text=False):
    """Answer one passenger message and report what happens while it happens.

    This is a generator. It yields pairs (kind, value):
      ("tool", (name, arguments))  a tool is about to run
      ("text", text_so_far)        the whole visible reply up to now (not only the new piece),
                                   so the screen can simply replace what it shows
      ("done", final_reply)        always the last one

    text:        what the passenger typed or said (already transcribed)
    history:     earlier turns as [{"role": ..., "content": ...}] (text only)
    image_paths: optional list of images that belong to this message
    hold_text:   show nothing until the reply is complete (for models that may write their
                 reasoning without an opening <think> tag, which cannot be spotted early)
    """
    extra_params = extra_params or {}
    gave_up = "Sorry, I couldn't finish this request. Please try again or contact the DemoAir help desk."
    messages = (
        [{"role": "system", "content": system_prompt}]
        + trim_history(history)
        + [{"role": "user", "content": build_user_content(text, image_paths)}]
    )

    # Booking references the reply may mention: typed by the passenger now or earlier.
    # Tool results are added inside the loop.
    known_refs = booking_refs(text)
    for message in history:
        if message["role"] == "user":
            known_refs |= booking_refs(message["content"])

    for _ in range(MAX_TOOL_ROUNDS):
        stream = client.chat.completions.create(
            model=model, messages=messages, tools=tools, stream=True, **extra_params
        )
        raw, shown, calls = "", "", []
        for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            for piece in delta.tool_calls or []:
                add_tool_call_piece(calls, piece)
            if delta.content:
                raw += delta.content
                visible = visible_text(raw)
                if not hold_text and not calls and visible != shown:
                    shown = visible
                    yield "text", shown

        # No tool calls: this is the final answer for the passenger
        if not calls:
            final = strip_thinking(raw) or gave_up
            # Only a warning, the reply is not changed. With an image in the request I skip
            # the check, because the code cannot see what the model read in the picture.
            unknown_refs = booking_refs(final) - known_refs
            if verbose and unknown_refs and not image_paths:
                print(f"  [warning] booking reference not from the passenger or a tool: {', '.join(sorted(unknown_refs))}")
            yield "done", final
            return

        # Text written before a tool call is not the answer, so it is taken off the screen
        if shown:
            yield "text", ""

        for number, call in enumerate(calls):
            call["id"] = call["id"] or f"call_{len(messages)}_{number}"

        # Remember that the assistant asked for these tools (plain dictionary format)
        messages.append({
            "role": "assistant",
            "content": raw or None,
            "tool_calls": [
                {"id": c["id"], "type": "function",
                 "function": {"name": c["name"], "arguments": c["arguments"]}}
                for c in calls
            ],
        })
        # Run each tool and send its result back, linked by tool_call_id
        for c in calls:
            yield "tool", (c["name"], c["arguments"])
            tool_call = SimpleNamespace(function=SimpleNamespace(name=c["name"], arguments=c["arguments"]))
            result = run_tool(tool_call, verbose)
            known_refs |= booking_refs(result)
            messages.append({"role": "tool", "tool_call_id": c["id"], "content": result})

    yield "done", gave_up


def final_reply(events):
    """Run a stream to the end and return only the finished reply."""
    for kind, value in events:
        if kind == "done":
            return value


def chat_with_tools(client, model, text, history, image_paths=None, extra_params=None,
                    system_prompt=SYSTEM_PROMPT, tools=TOOLS, verbose=True):
    """Same as stream_chat_with_tools, but only returns the finished reply (for the notebooks)."""
    return final_reply(stream_chat_with_tools(
        client, model, text, history, image_paths=image_paths, extra_params=extra_params,
        system_prompt=system_prompt, tools=tools, verbose=verbose,
    ))


def stream_answer(provider, client, text, history, image_paths=None, verbose=True, model=None):
    """Answer one passenger message with the models and settings of a provider.

    model: a different chat model than the default of the provider (optional)

    If the provider's vision model can also call tools (OpenAI), the image goes straight
    into the chat loop. If not (Ollama), the vision model first writes out the text of
    the image, and the chat model gets that text instead of the image.
    """
    settings = get_provider(provider)
    model = model or settings["chat_model"]

    if image_paths and not settings["vision_has_tools"]:
        yield "tool", ("read_image", "")
        image_text = read_image_text(client, settings["vision_model"], image_paths)
        if verbose:
            print(f"  [vision] {settings['vision_model']} read: {image_text[:150]!r}")
        text = f"{text}\n\n[Text read from the attached image]\n{image_text}"
        image_paths = None

    # I only know that the default Ollama model writes no reasoning text. For another
    # Ollama model the reply is shown when it is complete.
    hold_text = provider == "ollama" and model != settings["chat_model"]

    yield from stream_chat_with_tools(
        client, model, text, history, image_paths=image_paths,
        extra_params=settings["extra_params"], verbose=verbose, hold_text=hold_text,
    )


def answer(provider, client, text, history, image_paths=None, verbose=True, model=None):
    """Same as stream_answer, but only returns the finished reply (for the notebooks)."""
    return final_reply(stream_answer(
        provider, client, text, history, image_paths=image_paths, verbose=verbose, model=model,
    ))
