"""Settings for all model providers in one place.

Every provider here has an OpenAI-compatible Chat Completions endpoint, so the same
`openai` client and the same tool-calling loop work for all of them. Only the URL,
the key name and the model names change.

I checked the model names and URLs in the provider docs in December 2026.
Only the providers I tested myself are marked as verified.
"""

PROVIDERS = {
    "openai": {
        "label": "OpenAI",
        "base_url": None,  # None = the normal OpenAI address
        "env_key": "OPENAI_API_KEY",
        "chat_model": "gpt-6-luna",
        "vision_model": "gpt-6-luna",
        # gpt-6-luna reads images and calls tools in the same request
        "vision_has_tools": True,
        # tool calling on Chat Completions needs reasoning effort "none" (OpenAI docs)
        "extra_params": {"reasoning_effort": "none"},
        "verified": True,
    },
    "ollama": {
        "label": "Ollama (local, open source)",
        # Can be changed with OLLAMA_BASE_URL in .env (for example on Colab)
        "base_url": "http://localhost:11434/v1",
        "env_key": None,  # Ollama needs no key
        # Small models from the Ollama library. I run them on a Google Colab T4 GPU
        # (notebook 04); both fit into its 16 GB of GPU memory together.
        "chat_model": "qwen3:4b-instruct",  # 2.5 GB, the version without thinking
        "vision_model": "gemma3:4b",        # 3.4 GB, reads images but has no tool support
        # So images go through two steps: gemma3 reads the image, qwen3 uses the tools
        "vision_has_tools": False,
        # The plain "qwen3:4b" tag is a Thinking build, and its thinking cannot be switched
        # off (Qwen model card). That is why I use the instruct tag above. "none" asks
        # Ollama for no thinking, in case I change to a model that can switch it off.
        "extra_params": {"reasoning_effort": "none"},
        "verified": True,
    },
    "anthropic": {
        "label": "Anthropic (Claude)",
        "base_url": "https://api.anthropic.com/v1/",
        "env_key": "ANTHROPIC_API_KEY",
        "chat_model": "claude-sonnet-5-6",
        "vision_model": "claude-sonnet-5-6",
        "vision_has_tools": True,
        "extra_params": {},  # reasoning_effort is ignored by this endpoint
        "verified": False,
    },
    "gemini": {
        "label": "Google Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "env_key": "GEMINI_API_KEY",
        "chat_model": "gemini-helium",
        "vision_model": "gemini-helium",
        "vision_has_tools": True,
        "extra_params": {},
        "verified": False,
    },
    "xai": {
        "label": "xAI (Grok)",
        "base_url": "https://api.grok.com/v1",
        "env_key": "XAI_API_KEY",
        "chat_model": "grok-4.7",
        # The xAI docs only mention images as https links. Our images are sent
        # as base64 data, so image input may not work here (not tested).
        "vision_model": "grok-4.7",
        "vision_has_tools": True,
        "extra_params": {},
        "verified": False,
    },
}

DEFAULT_PROVIDER = "openai"

# Speech-to-text models
OPENAI_TRANSCRIBE_MODEL = "gpt-transcribe"
LOCAL_WHISPER_MODEL = "openai/whisper-small"  # 244M parameters, small enough for a free Colab GPU


def get_provider(name):
    """Return the settings of one provider, with a clear error for a wrong name."""
    if name not in PROVIDERS:
        raise ValueError(f"Unknown provider '{name}'. Choose one of: {', '.join(PROVIDERS)}")
    return PROVIDERS[name]
