"""The chat function of the assistant: history, images and the tool-calling loop.

The loop is the one from notebook 02. The passenger message can contain images, and the
client and model are parameters, so the same loop works for every provider in src/config.py.
"""

import os
from pathlib import Path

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


def chat_with_tools(client, model, text, history, image_paths=None, extra_params=None,
                    system_prompt=SYSTEM_PROMPT, tools=TOOLS, verbose=True):
    """Answer one passenger message, using tools as often as the model needs.

    text:        what the passenger typed or said (already transcribed)
    history:     earlier turns as [{"role": ..., "content": ...}] (text only)
    image_paths: optional list of images that belong to this message
    """
    extra_params = extra_params or {}
    messages = (
        [{"role": "system", "content": system_prompt}]
        + trim_history(history)
        + [{"role": "user", "content": build_user_content(text, image_paths)}]
    )

    for _ in range(MAX_TOOL_ROUNDS):
        response = client.chat.completions.create(model=model, messages=messages, tools=tools, **extra_params)
        reply = response.choices[0].message

        # No tool calls: this is the final answer for the passenger
        if not reply.tool_calls:
            return reply.content

        # Remember that the assistant asked for these tools (plain dictionary format)
        messages.append({
            "role": "assistant",
            "content": reply.content,
            "tool_calls": [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in reply.tool_calls
            ],
        })
        # Run each tool and send its result back, linked by tool_call_id
        for tc in reply.tool_calls:
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": run_tool(tc, verbose)})

    return "Sorry, I couldn't finish this request. Please try again or contact the DemoAir help desk."


def answer(provider, client, text, history, image_paths=None, verbose=True):
    """Answer one passenger message with the models and settings of a provider.

    If the provider's vision model can also call tools (OpenAI), the image goes straight
    into chat_with_tools. If not (Ollama), the vision model first writes out the text of
    the image, and the chat model gets that text instead of the image.
    """
    settings = get_provider(provider)

    if image_paths and not settings["vision_has_tools"]:
        image_text = read_image_text(client, settings["vision_model"], image_paths)
        if verbose:
            print(f"  [vision] {settings['vision_model']} read: {image_text[:150]!r}")
        text = f"{text}\n\n[Text read from the attached image]\n{image_text}"
        image_paths = None

    return chat_with_tools(
        client, settings["chat_model"], text, history,
        image_paths=image_paths, extra_params=settings["extra_params"], verbose=verbose,
    )
