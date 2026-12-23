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
- Scope stays small: no FastAPI, Docker or database in this project.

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

## Remaining plan
- Stage 4: open-source path (Ollama + Hugging Face Whisper).
- Stage 5: notebooks import from `src/`.
- Stage 6: Gradio app.
- Stage 7: tests.
- Stage 8: evaluation.
- Stage 9: Colab notebook.
- Stage 10: GitHub Actions + Hugging Face Spaces deployment.
- Stage 11: final README and launch.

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
- Stage 3 written (before the owner's test run): notebook 03 (images + speech). Code moved to src/ early:
  src/tools.py (data, 4 tools, TOOLS, run_tool), src/prompts.py (SYSTEM_PROMPT with image + voice rules),
  src/llm.py (chat_with_tools(client, model, text, history, image_paths, extra_params), history helpers),
  src/vision.py (image_to_data_url), src/speech.py (transcribe_openai, voice_message_text).
  Notebook 02 still has its own copy (development record). Dataset overview tables added to notebook 02.
  Samples in data/samples/ (3 PNG made by scripts/make_samples.py, 2 synthetic WAV from espeak-ng).
  Design: images are NOT kept in history (text note only); prompt makes the assistant repeat details read
  from the image. gpt-transcribe: prompt + keywords via extra_body, 25 MB limit, price 0.0045 USD/min.
  Owner ran notebook 03 (all outputs saved): "Expected behaviour" blocks replaced by "Output from my run" +
  Observations, Results added to the Summary, spelled-codes limitation added.
- Stage 3 done. Results: images work (boarding pass, e-ticket shows live status 12:00 not printed 11:15,
  receipt refused, seat change works across turns without the image; the model re-calls get_booking in turn 2,
  not expected but harmless). Voice: baggage question fine; spelled booking reference DA7K2M was transcribed as
  "D7K2M" (no hints) and "D seven K two M" (with hints), both lose the "A", lookup failed, assistant asked to
  repeat (safe). Hints did not help; _clean_code does not convert spoken digits. Each test run once, synthetic audio.
  Open point for Stage 4/6: compare Whisper on the same clip; test with the owner's own voice in the Gradio app.
- Stage 4 written (before the owner's test run). Owner asked to keep it simple (no extra variants).
  src/config.py: PROVIDERS registry (base_url, env_key, chat_model, vision_model, vision_has_tools,
  extra_params, verified). Checked Dec 2026: Ollama qwen3:4b (chat+tools, replaced after the run, see below) + gemma3:4b (vision, NO tools);
  Anthropic https://api.anthropic.com/v1/ claude-sonnet-5-6; Gemini .../v1beta/openai/ gemini-helium,
  key GEMINI_API_KEY; xAI moved to https://api.grok.com/v1 grok-4.7 (images: https URLs only, untested).
  src/llm.py: get_client(provider, api_key), answer(provider, ...) does two-step images when
  vision_has_tools is False (vision.read_image_text -> "[Text read from the attached image]" -> chat loop).
  src/speech.py: transcribe_local() with openai/whisper-small via transformers pipeline (needs ffmpeg),
  voice_message_text(..., backend="local"). pyproject: extra "local" (torch, transformers), CPU torch index.
  Notebook 04 runs on Google Colab with a T4 GPU (owner's decision): setup cells clone the repo, pip install,
  install Ollama (install.sh + zstd/pciutils), `ollama serve` in background, pull models; OpenAI key from
  Colab secrets (optional, speed comparison only). Project texts must not mention the owner's laptop specs.
- Stage 4 run on Colab T4 and written up (notebook 04). Results with qwen3:4b: policy, tool and edge case answers
  correct; images work in two steps (gemma3 read the codes correctly, wrote "PASSERGER"); Whisper heard "the A7K2M",
  gpt-transcribe "D7K2M"; 12.5-59.1 s vs 2.4-2.8 s for OpenAI on the same 3 questions; first request 160 s.
  Bug: reasoning leaked into replies. qwen3:4b is the Thinking-2507 build, which cannot switch thinking off.
  Fix after the run: chat model qwen3:4b-instruct + strip_thinking() in src/llm.py.
  Not yet confirmed: owner reruns notebook 04 on Colab (new check cell; tool calling with the instruct tag).
  Open: "seat change after image" passed only because the leaked reasoning (with ref and name) was in history;
  retest, the reply itself did not repeat the details. In the voice test qwen3 suggested "DA7K2M";
  added a prompt rule and a verbose-only warning in chat_with_tools (booking_refs), also not yet confirmed.
