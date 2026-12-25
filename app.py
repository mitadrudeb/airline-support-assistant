"""The DemoAir support assistant as a Gradio app.

Run it with:  uv run python app.py
"""

import os

import gradio as gr
from dotenv import load_dotenv

from src.app_helpers import (SPEECH_CHOICES, chat_turn, demo_data_sections, image_examples,
                             is_local_request, provider_choices, text_examples, voice_examples,
                             voice_turn)
from src.config import DEFAULT_PROVIDER, PROVIDERS
from src.tools import reset_data

load_dotenv()  # API keys from .env

# First rule: without it Gradio cuts off the provider list inside the sidebar.
# Second rule: an attached image stays small, so the answer under it is still visible.
CSS = """
.sidebar .form, .sidebar .block { overflow: visible !important; }
#chat .message-row img { max-height: 180px; width: auto; }
"""


def on_provider_change(provider):
    """Fill in the default model and empty the key box, so a key never goes to another company."""
    return PROVIDERS[provider]["chat_model"], ""


def on_message(user_input, chat, history, provider, model, api_key, request: gr.Request):
    """One chat turn. The key from .env is only for a browser on this computer."""
    local = is_local_request(request.client.host, request.headers)
    yield from chat_turn(user_input, chat, history, provider, model, api_key, allow_env_key=local)


def on_voice(audio_path, chat, history, provider, model, api_key, backend, request: gr.Request):
    """A new recording: transcribe it, answer it and empty the recorder for the next one."""
    if not audio_path:  # emptying the recorder also counts as a change
        yield gr.skip(), gr.skip(), gr.skip()
        return
    local = is_local_request(request.client.host, request.headers)
    for new_chat, new_history in voice_turn(audio_path, chat, history, provider, model, api_key,
                                            backend, allow_env_key=local):
        yield new_chat, new_history, None


def on_reset():
    """Original demo data and an empty chat (old messages could mention a changed seat)."""
    reset_data()
    gr.Info("Demo data reset. The chat was cleared.")
    return [], []


with gr.Blocks(title="DemoAir support assistant") as demo:
    history = gr.State([])

    with gr.Sidebar():
        provider = gr.Dropdown(provider_choices(), value=DEFAULT_PROVIDER, label="Provider")
        model = gr.Textbox(PROVIDERS[DEFAULT_PROVIDER]["chat_model"], label="Model name")
        api_key = gr.Textbox(label="API key", type="password",
                             placeholder="Paste your own key")
        speech = gr.Radio(SPEECH_CHOICES, value="openai", label="Speech-to-text")
        reset_button = gr.Button("Reset demo data")

    gr.Markdown("## DemoAir support assistant\n**DemoAir is fictional. No real bookings.**")
    with gr.Accordion("About DemoAir and its demo data", open=False):
        for title, text in demo_data_sections():
            with gr.Tab(title):
                gr.Markdown(text)
    chatbot = gr.Chatbot(label="Chat", height=360, elem_id="chat")
    # One box for text and an image: the clip button attaches, Enter or the arrow sends
    message = gr.MultimodalTextbox(
        show_label=False, placeholder="Ask about flights, bags, check-in or seats",
        sources=["upload"], file_types=["image"], autofocus=True,
    )
    audio = gr.Audio(sources=["microphone", "upload"], type="filepath",
                     label="Voice message (sent when you stop recording)")
    # A click only fills the input box, the visitor still sends it
    gr.Examples(text_examples(), inputs=message, label="Try one of these")
    gr.Examples(image_examples(), inputs=message, label="Or try a sample image")
    # A voice clip is sent at once, like a recording
    gr.Examples(voice_examples(), inputs=audio, label="Or try a sample voice clip")

    chat_event = message.submit(
        on_message,
        inputs=[message, chatbot, history, provider, model, api_key],
        outputs=[chatbot, history, message],
    )
    voice_event = audio.change(
        on_voice,
        inputs=[audio, chatbot, history, provider, model, api_key, speech],
        outputs=[chatbot, history, audio],
    )
    # .input fires only when the user changes the dropdown
    provider.input(on_provider_change, provider, [model, api_key])
    # cancels: a reply that is still streaming must not come back after the reset
    reset_button.click(on_reset, outputs=[chatbot, history], cancels=[chat_event, voice_event])
    chatbot.clear(lambda: [], outputs=history)  # the bin icon must clear the model's memory too


if __name__ == "__main__":
    # No public share link, and only this computer can open the app. A Hugging Face
    # Space needs its own address, and there the key in .env is not used at all.
    host = None if os.getenv("SPACE_ID") else "127.0.0.1"
    demo.launch(server_name=host, share=False, css=CSS, max_file_size="10mb")
