"""The chat function of the assistant: history, images and the tool-calling loop.

The loop is the one from notebook 02. New in this module: the passenger message can
contain images, and the client and model are parameters, so the same code can later
talk to other providers.
"""

from pathlib import Path

from src.prompts import SYSTEM_PROMPT
from src.tools import TOOLS, run_tool
from src.vision import image_to_data_url

MAX_TOOL_ROUNDS = 5
MAX_HISTORY_MESSAGES = 20  # 10 passenger messages + 10 replies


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
