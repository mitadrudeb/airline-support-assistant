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
  Run each case 3 times per model. Include: seat change after image (failed on OpenAI in the
  Stage 5 run, possibly caused by the new booking-reference rule), pet question (invented rule),
  cancelled flight HB6N1W, e-ticket delay, 26 kg bag fee.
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
- Stage 4 done (notebook 04, run twice on Colab T4). Run 1 qwen3:4b (Thinking-2507 build, cannot switch thinking off):
  reasoning leaked into replies, 3.8-59.1 s, suggested "DA7K2M" in the voice test. Fix: qwen3:4b-instruct,
  strip_thinking(), prompt rule + verbose warning for booking codes (booking_refs).
  Run 2 (outputs saved): no thinking text, 0.4-4.8 s, no code suggested; but invented a pet rule, no tool call for
  HB6N1W (cancelled) and e-ticket (showed printed 11:15), seat change after image not completed, seat list skipped.
  Images fine in two steps; Whisper "the A7K2M" vs gpt-transcribe "D7K2M". Prompt not changed again.
  Open: measure qwen3 reliability with repeated runs in Stage 8.
- Stage 5 done: notebooks 03 and 04 import all shared code from src/, including src/notebook_helpers.py (ask,
  ask_by_voice). Model names only in src/config.py (01 and 02 read it too). Notebook 02 keeps its own copy.
  Owner reran 03 and 04: no errors, same request to the model as before. Outputs vary between runs:
  gpt-6-luna asked for an extra confirmation in the seat change after an image (03; earlier run changed the seat);
  qwen3:4b-instruct passed e-ticket this time (failed before), 26 kg fee wording misleading, still invents the pet
  rule, skips the cancelled booking lookup, does not finish seat change after image. Measure in Stage 8.
- Stage 6 done (app.py + src/app_helpers.py): sidebar (provider, model, key, speech choice, reset), demo data
  tabs, streaming with tool notes and hidden think blocks (stream_chat_with_tools in src/llm.py; chat_with_tools
  and answer() use it too), friendly errors, image upload, microphone/audio with OpenAI or local Whisper.
  The key in .env is only used for a browser on the same computer (is_local_request); others paste their own.
  No owner key in Spaces, CI or a shared Colab notebook. Owner ran each step and reports it works.
  Open: transcripts of the spelled booking reference with the owner's own voice were not recorded yet.
- Stage 7 done: 42 offline tests in tests/ (fake models, no API key needed). Owner ran them: 42 passed.
- Stage 8 done (notebooks/05_evaluation.ipynb, src/evaluation.py; Colab T4, code b54d653, 3 runs per case):
  gpt-6-luna 15/15; qwen3:4b-instruct 7/15 by the checks, 5/15 after reading (bag fee adds the extra bag fee).
  qwen3 fails: invented pet rule 0/3, e-ticket without status tool 0/3, bag fee 0/3, one cancelled lookup.
  Seat change after image 3/3 on both (the question names 15A). Bag fee check tightened after the run.
  gpt-6-luna asks for the seat confirmation twice in one reply; also without streaming, so it is model
  output, not app code.
  Prompt unchanged.
- Stage 9 closed without new work: notebooks 04/05 are the Colab option; app not run on Colab (free-tier web UI rule).
- Stage 10: .github/workflows/tests.yml runs pytest. Owner decided (Dec 2026): no hosted demo. A new Gradio Space
  needs PRO, free accounts get 2 ZeroGPU Spaces and both are used; keep the AI Image Captioner Space. DemoAir is
  shown with screenshots in docs/screenshots/.
- Stage 11: final README written and approved by the owner (without an API keys section). Launch post not written yet.
