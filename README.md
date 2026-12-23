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

## Project structure

```
airline-support-assistant/
├── data/
│   ├── airline_data.json   mock flights, free seats and bookings
│   └── samples/            fictional boarding pass, e-ticket, receipt and two voice clips
├── notebooks/              where I try every idea step by step
├── src/                    code moved out of the notebooks (tools, prompts, chat loop, vision, speech)
├── scripts/                helper scripts (setup check, sample image generator)
├── tests/                  small pytest tests (planned)
└── app.py                  the Gradio app (planned)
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
- [x] Stage 1: chat with history (`notebooks/01_chat_and_history.ipynb`)
- [x] Stage 2: tool calling with mock airline data (`notebooks/02_tool_calling.ipynb`)
- [x] Stage 3: image and audio input (`notebooks/03_image_and_audio.ipynb`). Images work well; a spelled booking reference was not transcribed correctly yet (see the notebook)
- [x] Stage 4: open-source version with Ollama and Whisper (`notebooks/04_open_source_models.ipynb`). Tools and images worked on a Colab T4, much slower than OpenAI. The chat model wrote its reasoning into the replies; and once suggested a booking reference that was never said. I changed the code for both after the run and still have to confirm it
- [ ] Stage 5: notebooks import from `src/`
- [ ] Stage 6: Gradio app
- [ ] Stage 7: tests
- [ ] Stage 8: evaluation
- [ ] Stage 9: Colab notebook
- [ ] Stage 10: GitHub Actions and Hugging Face Spaces deployment
- [ ] Stage 11: final README and launch

---

## Connect

I am Mitadru Deb, a Data Analyst working with Python, SQL, Power BI and Generative AI. Feedback and questions are welcome.

- LinkedIn: [linkedin.com/in/mitadrudeb](https://www.linkedin.com/in/mitadrudeb/)
- GitHub: [github.com/mitadrudeb](https://github.com/mitadrudeb)
