# Airline Support Assistant

> Work in progress. I am building this project stage by stage and I will update this README as I go.

## What I am building

A customer support assistant for a made-up airline called **DemoAir**. A passenger can type a question, upload a picture of a ticket, or ask with their voice. The assistant answers questions about baggage, check-in and flights, and it can call small Python functions (tools) to look up flight status, seat availability and bookings.

All the airline data is **mock data** that I wrote myself. Nothing here makes a real booking or touches a real reservation.

I am building it in two ways so I can compare them:

1. **Frontier version**: OpenAI models through the API, using your own API key. The same code can also switch to Claude, Gemini or Grok through their OpenAI-compatible endpoints.
2. **Open-source version**: Ollama for chat and image understanding, and Whisper from Hugging Face for speech-to-text. This runs locally, or on Google Colab when a GPU is needed.

## Screenshots

These are from the app running on my computer with `gpt-6-luna`.

**A 30-second tour:** the demo data, the providers, a boarding pass image, a seat change, a voice question and the reset. The waiting time for the model is shortened.

![A short tour of the app's features](docs/screenshots/demo.gif)

**A boarding pass image.** The assistant reads the flight from the picture and looks up its current status.

![The app answering a question about an attached boarding pass](docs/screenshots/boarding_pass.jpg)

**A seat change.** It checks the booking and the free seats, asks for a "yes", and only then changes the seat in the mock data.

![The app asking for confirmation and then changing a seat](docs/screenshots/seat_change.jpg)

I do not host a live demo. You can run the app on your own computer with your own API key.

## Why I picked this project

I wanted to go beyond simple question-answering. This project made me learn:

- how to keep conversation history so follow-up questions work
- how function calling (tool calling) really works, step by step
- how to send images and audio to a model
- how to switch between different models without rewriting the app
- how to build a proper Gradio interface with events

## Project structure

```
airline-support-assistant/
├── data/
│   ├── airline_data.json   mock flights, free seats and bookings
│   └── samples/            fictional boarding pass, e-ticket, receipt and two voice clips
├── notebooks/              where I try every idea step by step
├── src/                    code moved out of the notebooks (tools, prompts, chat loop, vision, speech)
├── scripts/                helper scripts (setup check, sample image generator)
├── tests/                  offline pytest tests with a fake model
└── app.py                  the Gradio app
```

## Setup (so far)

I use [uv](https://docs.astral.sh/uv/) to manage the environment.

```bash
git clone https://github.com/mitadrudeb/airline-support-assistant.git
cd airline-support-assistant
uv sync                      # creates .venv and installs the packages
cp .env.example .env         # then open .env and paste your own key
uv run python scripts/check_setup.py
uv run python app.py         # the app opens on http://127.0.0.1:7860
uv run pytest                # the tests need no API key
```

For speech-to-text with local Whisper, also run `uv sync --extra local`.

Your keys stay in `.env`, which is in `.gitignore`, so they never go to GitHub.

## Progress

- [x] Stage 0: project setup
- [x] Stage 1: chat with history (`notebooks/01_chat_and_history.ipynb`)
- [x] Stage 2: tool calling with mock airline data (`notebooks/02_tool_calling.ipynb`)
- [x] Stage 3: image and audio input (`notebooks/03_image_and_audio.ipynb`). Images work well; a spelled booking reference was not transcribed correctly yet (see the notebook)
- [x] Stage 4: open-source version with Ollama and Whisper (`notebooks/04_open_source_models.ipynb`). On a Colab T4 the instruct model replies about as fast as OpenAI, but it is less reliable: in my runs it invented a rule and skipped some tool calls
- [x] Stage 5: notebooks 03 and 04 import their shared code from `src/`
- [x] Stage 6: Gradio app (`app.py`)
- [x] Stage 7: tests
- [x] Stage 8: evaluation (`notebooks/05_evaluation.ipynb`). `gpt-6-luna` passed 15 of 15 runs, `qwen3:4b-instruct` 5 of 15 after I read the replies
- [x] Stage 9: Colab option, covered by notebooks 04 and 05. I do not run the app itself on Colab
- [x] Stage 10: tests with GitHub Actions. No hosted demo
- [ ] Stage 11: final README and launch

---

## Connect

I am Mitadru Deb, a Data Analyst working with Python, SQL, Power BI and Generative AI. Feedback and questions are welcome.

- LinkedIn: [linkedin.com/in/mitadrudeb](https://www.linkedin.com/in/mitadrudeb/)
- GitHub: [github.com/mitadrudeb](https://github.com/mitadrudeb)
