# Airline Support Assistant

[![tests](https://github.com/mitadrudeb/airline-support-assistant/actions/workflows/tests.yml/badge.svg)](https://github.com/mitadrudeb/airline-support-assistant/actions/workflows/tests.yml)

A customer support assistant for **DemoAir**, an airline I made up. A passenger can type a question, attach a picture of a ticket, or ask by voice. The assistant answers questions about baggage and check-in, looks up flights and bookings, and can change a seat.

It works with OpenAI and with open-source models, using the same tool-calling loop.

> All airline data is mock data that I wrote myself. Nothing here makes a real booking or touches a real reservation.

## A 30-second tour

The demo data, the providers, a boarding pass image, a seat change, a voice question and the reset. The waiting time for the model is shortened. The voice question is one of my sample clips.

![A short tour of the app's features](docs/screenshots/demo.gif)

I do not host a live demo. You can run the app on your own computer with your own API key.

## What it can do

- **Text chat** that streams the answer and remembers earlier turns
- **Tool calling** on mock data: flight status, free seats, booking lookup and seat change
- **Images:** it reads a boarding pass or an e-ticket and checks the current status, because the printed time can be out of date
- **Voice:** speech-to-text with OpenAI, or with Whisper running locally
- **Seat changes only after a clear "yes"**, and only in the data in memory
- **A choice of provider** in the sidebar
- **Friendly error messages** for a wrong key, a stopped Ollama server or no internet

| | |
|---|---|
| ![The app answering a question about a boarding pass](docs/screenshots/boarding_pass.jpg) | ![The app asking for confirmation and changing a seat](docs/screenshots/seat_change.jpg) |

## How it works

```mermaid
flowchart LR
    V[Voice] -->|speech-to-text| T[Text]
    T --> L[Chat model]
    I[Image] --> L
    L -->|asks for a tool| F[Python tools]
    F -->|result| L
    D[(Mock data)] --- F
    L --> A[Streamed answer]
```

The model never reads the data file itself. It asks for a tool, my code runs the function and sends the result back, and this repeats until the model has its answer. With Ollama, a separate vision model first copies the text out of an image, because that model cannot call tools.

## Providers

| Provider | Chat model | Tested by me |
|---|---|---|
| OpenAI | `gpt-6-luna` | Yes: notebooks, app and evaluation |
| Ollama (open source) | `qwen3:4b-instruct`, with `gemma3:4b` for images | Yes, in notebooks on a Colab T4. Not yet run through the app |
| Anthropic (Claude) | `claude-sonnet-5-6` | No |
| Google Gemini | `gemini-helium` | No |
| xAI (Grok) | `grok-4.7` | No. Image input may not work |

All of them offer an OpenAI-compatible endpoint, so they are settings in [`src/config.py`](src/config.py) and not separate code. The three untested ones are written from the provider documentation; I have no keys for them.

## Run it yourself

You need Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/mitadrudeb/airline-support-assistant.git
cd airline-support-assistant
uv sync                          # creates .venv and installs the packages
cp .env.example .env             # then open .env and paste your own key
uv run python app.py             # the app opens on http://127.0.0.1:7860
```

`uv run python scripts/check_setup.py` shows what is installed and which keys were found.

**Optional, local speech-to-text.** It needs ffmpeg, and it downloads the Whisper model the first time.

```bash
uv sync --extra local
```

**Optional, open-source chat.** Install [Ollama](https://ollama.com), then download the two models and choose "Ollama" in the sidebar.

```bash
ollama pull qwen3:4b-instruct
ollama pull gemma3:4b
```

Without a strong GPU, these models can be slow. Notebooks 04 and 05 run them on a free Colab GPU.

## Evaluation

A model does not answer the same way every time, so I ran five difficult cases 3 times on each model ([notebook 05](notebooks/05_evaluation.ipynb)).

| Case | `gpt-6-luna` | `qwen3:4b-instruct` |
|---|---|---|
| Seat change after a boarding pass image | 3/3 | 3/3 |
| Question with no policy (pets) | 3/3 | 0/3 |
| Booking on a cancelled flight | 3/3 | 2/3 |
| E-ticket of a delayed flight | 3/3 | 0/3 |
| Fee for a 26 kg bag | 3/3 | 0/3 |
| **Total** | **15/15** | **5/15** |

The open-source model invented a rule about pets, read the old time from the e-ticket without checking the flight, and added the fee for an extra bag to an overweight bag.

My checks in code first counted 7/15 for `qwen3`. Two bag fee answers passed although the total was wrong, so I read the replies, corrected the result and made that check stricter.

## Known limits

- **Spelled booking references are often misheard.** With synthetic audio, both speech-to-text options lost a letter. The assistant then asks the passenger to repeat or type it.
- **`gpt-6-luna` sometimes asks for the seat confirmation twice** in one reply.
- **The data is shared.** Everyone using the same running app sees the same seats, and "Reset demo data" resets them for all.
- **The evaluation is small:** 3 runs per case, clean sample images and typed questions.
- **The prompt was not tuned after the evaluation**, so the numbers describe the app as it is.

## How I built it

I tried every idea in a notebook first and then moved the working code into `src/`. The notebooks keep my real outputs, including the failures.

| Notebook | Topic | Colab |
|---|---|---|
| [01](notebooks/01_chat_and_history.ipynb) | Chat and conversation history | |
| [02](notebooks/02_tool_calling.ipynb) | Tool calling with mock airline data | |
| [03](notebooks/03_image_and_audio.ipynb) | Image and voice input | |
| [04](notebooks/04_open_source_models.ipynb) | Ollama and local Whisper | [Open](https://colab.research.google.com/github/mitadrudeb/airline-support-assistant/blob/main/notebooks/04_open_source_models.ipynb) |
| [05](notebooks/05_evaluation.ipynb) | Evaluation with repeated runs | [Open](https://colab.research.google.com/github/mitadrudeb/airline-support-assistant/blob/main/notebooks/05_evaluation.ipynb) |

```
airline-support-assistant/
├── app.py              the Gradio app: page layout and events
├── src/                tools, prompts, chat loop, vision, speech, evaluation, app helpers
├── data/               mock flights and bookings, sample images and voice clips
├── notebooks/          the development log
├── tests/              offline tests with a fake model
├── scripts/            setup check and sample image generator
└── docs/screenshots/   pictures and the tour used in this README
```

## Tests

```bash
uv run pytest
```

The tests use a fake model, so they need no API key and cost nothing. GitHub Actions runs them on every push to `main` and on pull requests.

## License

[MIT](LICENSE)

## Connect

I am Mitadru Deb, a Data Analyst working with Python, SQL, Power BI and Generative AI. Feedback and questions are welcome.

- LinkedIn: [linkedin.com/in/mitadrudeb](https://www.linkedin.com/in/mitadrudeb/)
- GitHub: [github.com/mitadrudeb](https://github.com/mitadrudeb)
