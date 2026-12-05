# Airline Support Assistant

> Work in progress. I am building this project stage by stage and I will update this README as I go.

## What I am building

A customer support assistant for a made-up airline called **DemoAir**. A passenger can type a question, upload a picture of a ticket, or ask with their voice. The assistant answers questions about baggage, check-in and flights, and it can call small Python functions (tools) to look up flight status, seat availability and bookings.

All the airline data is **mock data** that I wrote myself. Nothing here makes a real booking or touches a real reservation.

I am building it in two ways so I can compare them:

1. **Frontier version**: OpenAI models through the API, using your own API key. The same code can also switch to Claude, Gemini or Grok through their OpenAI-compatible endpoints.
2. **Open-source version**: Ollama for chat and image understanding, and Whisper from Hugging Face for speech-to-text. This runs locally, or on Google Colab when a GPU is needed.

## Why I picked this project

I wanted to go beyond simple question-answering. This project made me learn:

- how to keep conversation history so follow-up questions work
- how function calling (tool calling) really works, step by step
- how to send images and audio to a model
- how to switch between different models without rewriting the app
- how to build a proper Gradio interface with events

## Project structure (planned)

```
airline-support-assistant/
├── data/          mock airline data (flights, bookings, policies)
├── notebooks/     where I try every idea step by step
├── src/           reusable code moved out of the notebooks
├── tests/         small pytest tests
├── scripts/       helper scripts (setup check)
└── app.py         the Gradio app
```

## Setup (so far)

I use [uv](https://docs.astral.sh/uv/) to manage the environment.

```bash
git clone https://github.com/mitadrudeb/airline-support-assistant.git
cd airline-support-assistant
uv sync                      # creates .venv and installs the packages
cp .env.example .env         # then open .env and paste your own key
uv run python scripts/check_setup.py
```

Your keys stay in `.env`, which is in `.gitignore`, so they never go to GitHub.

## Progress

- [x] Stage 0: project setup
- [ ] Stage 1: chat with history
- [ ] Stage 2: tool calling with mock airline data
- [ ] Stage 3: image and audio input
- [ ] Stage 4: open-source version (Ollama + Whisper)
- [ ] Stage 5: moving code into `src/`
- [ ] Stage 6: Gradio app
- [ ] Stage 7: Colab notebook
- [ ] Stage 8: tests
- [ ] Stage 9: final README and deployment
