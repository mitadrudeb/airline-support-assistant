# CLAUDE.md – stable project instructions

## Project
Multimodal Airline Customer Support Assistant for a fictional airline "DemoAir".
Text, image and voice input; tool calling on mock data; Gradio UI; Colab option.
Standalone portfolio project of Mitadru Deb (github: mitadrudeb). Not part of a series.

## Decisions (approved)
- One tool-calling loop for every chat provider using the `openai` client with different `base_url`
  (OpenAI, Anthropic, Gemini, xAI/Grok, Ollama). OpenAI is the only provider the owner can test;
  the README marks only tested providers as "verified".
- Frontier: OpenAI chat + vision + transcription. Open source: Ollama (chat/tools + vision model)
  and Hugging Face Transformers Whisper for speech-to-text. Hugging Face models are downloaded and run
  inside the app, not through paid Inference Providers.
- No text-to-speech (left out on purpose).
- Colab notebook runs Ollama AND Hugging Face models on the GPU.
- Mock data in `data/airline_data.json`. Tools never make real bookings; the seat-change tool only
  changes in-memory data and says "demo only".
- Model names live in `src/config.py`; check them against current provider docs, never guess.
  OpenAI default chat model: `gpt-6-luna` (checked Dec 2026). On Chat Completions, tool calling needs
  `reasoning_effort="none"`. OpenAI transcription model: `gpt-transcribe`.
- Chat Completions API (not Responses) so every provider shares one format. History format =
  list of {"role", "content"} dicts (same as Gradio messages).
- Keys: `.env` locally (git-ignored), `.env.example` shipped, users can also paste a key in the UI.
  Never print or commit keys.

## Working style
- Build stage by stage; after each stage the owner runs it locally, then we move on.
- Notebooks first, then move working code into `src/` modules.
- Comments, docstrings, notebook markdown and README read as written by a beginner learner,
  semi-professional, first person. Not course material.
- Notebook markdown: B2 English, first person, a project log (what I built, why, what I saw).
  Never teaching/course tone and never AI-sounding self-praise lines (e.g. "this is easy to explain").
  Put the owner's real run outputs into the notebook as "Output from my run" when he shares them.
- Notebook structure: descriptive section headings (no "Step N"), documentation style: purpose,
  approach/design decisions, "Output from my run", **Observations**, Summary with Implemented /
  Results / Next. Slightly formal, B2, first person, not casual.
- Explanations to the owner in chat: simple B1-level English, line by line.
- When giving code changes: name the exact file and section, give the complete block.

## Environment
- Owner: Linux Mint, Python 3.12, uv, weak GPU (GeForce 940M) so heavy models go to Colab.
- `uv sync` to install; `uv run pytest` for tests; `uv run python app.py` for the app.
- Open-source deps (torch, transformers) are added in Stage 4 as a separate optional group.

## Progress
- Stage 0 done: structure, pyproject, .gitignore, .env.example, README draft, setup check script.
- Stage 1 written: notebooks/01_chat_and_history.ipynb (system prompt with DemoAir policies, chat(),
  chat_stream(), trim_history()). Owner ran it with his key: model gpt-6-luna works, history and
  the "never invent" test behaved correctly. Markdown rewritten to B2 project-log style.
- Stage 2 written: data/airline_data.json (8 flights, free seats, 5 bookings), notebook 02 with
  4 tools, TOOLS schemas, run_tool(), chat_with_tools() loop (MAX_TOOL_ROUNDS=5). History keeps only
  user/assistant text; tool messages live inside one turn. Streaming with tools left for Stage 6.
  Owner ran it: all scenarios passed (confirmation before seat change, parallel calls, no leaks).
  Both notebooks' markdown rewritten to documentation style with real outputs.
