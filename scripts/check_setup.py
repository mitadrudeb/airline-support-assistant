"""Quick check that my environment is ready before I start the notebooks.

Run it with:  uv run python scripts/check_setup.py

It does NOT call any API and never prints a full key. It only tells me
which packages are installed and which keys were found in my .env file.
"""

import importlib
import os
import sys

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
for key_name in ["OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GOOGLE_API_KEY", "XAI_API_KEY", "HF_TOKEN"]:
    value = os.getenv(key_name)
    if value:
        print(f"  OK   {key_name} starts with {value[:6]}...")
    else:
        print(f"  --   {key_name} not set (fine if I don't use this provider)")
