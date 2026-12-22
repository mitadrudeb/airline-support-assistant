"""Quick check that my environment is ready before I start the notebooks.

Run it with:  uv run python scripts/check_setup.py

It does NOT call any paid API and never prints a full key. It tells me which
packages are installed, which keys were found in my .env file, and whether
Ollama is running with the models I need.
"""

import importlib
import json
import os
import shutil
import sys
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

# load_dotenv() reads the .env file and puts the values into os.environ
load_dotenv(override=True)

print(f"Python version: {sys.version.split()[0]}")

# 1. Check that the main packages can be imported
print("\nPackages:")
for package in ["openai", "dotenv", "gradio", "ipykernel"]:
    try:
        module = importlib.import_module(package)
        version = getattr(module, "__version__", "installed")
        print(f"  OK   {package} {version}")
    except ImportError:
        print(f"  MISSING  {package}  -> run: uv sync")

# 2. Check which API keys are present (only show the first few characters)
print("\nAPI keys found in .env:")
for key_name in ["OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY", "HF_TOKEN"]:
    value = os.getenv(key_name)
    if value:
        print(f"  OK   {key_name} starts with {value[:6]}...")
    else:
        print(f"  --   {key_name} not set (fine if I don't use this provider)")

# 3. Open-source path: local Whisper packages, ffmpeg and Ollama (all optional)
print("\nOpen-source version (optional):")
for package in ["torch", "transformers"]:
    try:
        module = importlib.import_module(package)
        print(f"  OK   {package} {getattr(module, '__version__', 'installed')}")
    except ImportError:
        print(f"  --   {package} not installed -> run: uv sync --extra local")

if shutil.which("ffmpeg"):
    print("  OK   ffmpeg found (local Whisper needs it to read audio files)")
else:
    print("  --   ffmpeg not found -> on Ubuntu/Debian: sudo apt install ffmpeg")

# Ollama lists its downloaded models at <base_url>/models
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.config import PROVIDERS  # noqa: E402

ollama = PROVIDERS["ollama"]
base_url = os.getenv("OLLAMA_BASE_URL") or ollama["base_url"]
try:
    with urllib.request.urlopen(f"{base_url.rstrip('/')}/models", timeout=3) as response:
        pulled = {m["id"] for m in json.load(response)["data"]}
    print(f"  OK   Ollama is running at {base_url}")
    for model in [ollama["chat_model"], ollama["vision_model"]]:
        if model in pulled:
            print(f"  OK   Ollama model {model}")
        else:
            print(f"  --   Ollama model {model} missing -> run: ollama pull {model}")
except OSError:
    print(f"  --   Ollama is not running at {base_url} (fine if I don't use the open-source version)")
