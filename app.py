"""The DemoAir support assistant as a Gradio app.

Run it with:  uv run python app.py
"""

import gradio as gr
from dotenv import load_dotenv

from src.app_helpers import EXAMPLE_QUESTIONS, chat_turn, demo_data_sections, provider_choices
from src.config import DEFAULT_PROVIDER, PROVIDERS
from src.tools import reset_data

load_dotenv()  # API keys from .env

# Without this, Gradio cuts off the provider list inside the sidebar
CSS = ".sidebar .form, .sidebar .block { overflow: visible !important; }"


def on_provider_change(provider):
    """Fill in the default model and empty the key box, so a key never goes to another company."""
    return PROVIDERS[provider]["chat_model"], ""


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
                             placeholder="Empty = use the key in .env")
        reset_button = gr.Button("Reset demo data")

    gr.Markdown("## DemoAir support assistant\n**DemoAir is fictional. No real bookings.**")
    with gr.Accordion("About DemoAir and its demo data", open=False):
        for title, text in demo_data_sections():
            with gr.Tab(title):
                gr.Markdown(text)
    chatbot = gr.Chatbot(label="Chat", height=360)
    with gr.Row():
        message = gr.Textbox(show_label=False, placeholder="Ask about flights, bags, check-in or seats",
                             scale=8, autofocus=True)
        send_button = gr.Button("Send", variant="primary", scale=1)
    # A click only fills the text box, the visitor still presses Send
    gr.Examples(EXAMPLE_QUESTIONS, inputs=message, label="Try one of these")

    chat_event = gr.on(
        [message.submit, send_button.click],
        chat_turn,
        inputs=[message, chatbot, history, provider, model, api_key],
        outputs=[chatbot, history, message],
    )
    # .input fires only when the user changes the dropdown
    provider.input(on_provider_change, provider, [model, api_key])
    # cancels: a reply that is still streaming must not come back after the reset
    reset_button.click(on_reset, outputs=[chatbot, history], cancels=[chat_event])
    chatbot.clear(lambda: [], outputs=history)  # the bin icon must clear the model's memory too


if __name__ == "__main__":
    demo.launch(css=CSS)
