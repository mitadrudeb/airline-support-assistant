"""Small helpers that notebooks 03 and 04 use to run a test and print it.

They only print and keep the history. The real work is done by answer() in src/llm.py.
"""

import time

from src.llm import add_to_history, answer
from src.speech import voice_message_text


def ask(provider, client, samples_dir, text, image_name=None, history=None,
        show_time=False, label="Passenger"):
    """One passenger turn with an optional image from samples_dir.

    If a history list is given, the turn is saved in it.
    """
    image_paths = [samples_dir / image_name] if image_name else None
    print(f"{label}: {text}" + (f"   [image: {image_name}]" if image_name else ""))

    start = time.perf_counter()
    reply = answer(provider, client, text, history if history is not None else [], image_paths=image_paths)
    seconds = time.perf_counter() - start
    print(f"DemoAir:   {reply}")
    if show_time:
        print(f"           ({seconds:.1f} s)")
    print()

    if history is not None:
        add_to_history(history, text, reply, image_paths)
    return reply


def ask_by_voice(provider, client, samples_dir, audio_name, history=None,
                 backend="openai", show_time=False):
    """Transcribe a voice file, then handle the text like a typed message."""
    text = voice_message_text(client, samples_dir / audio_name, backend=backend)
    return ask(provider, client, samples_dir, text, history=history,
               show_time=show_time, label="Passenger (voice)")
