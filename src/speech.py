"""Speech-to-text: the OpenAI transcription API, or Whisper running locally.

The local version uses Hugging Face Transformers. torch and transformers are only
installed with the optional "local" group (uv sync --extra local), so they are
imported inside the function and the OpenAI-only setup still works without them.
"""

from pathlib import Path

from src.config import LOCAL_WHISPER_MODEL, OPENAI_TRANSCRIBE_MODEL

# From the OpenAI speech-to-text guide (December 2026)
SUPPORTED_FORMATS = {".flac", ".mp3", ".mp4", ".mpeg", ".mpga", ".m4a", ".ogg", ".wav", ".webm"}
MAX_FILE_MB = 25

# Context for the transcription model. Booking references and flight numbers are the
# words that a general speech model is most likely to get wrong.
DEFAULT_PROMPT = (
    "A passenger speaking to the DemoAir airline support assistant. "
    "Booking references have six letters and digits, flight numbers look like DA102, "
    "and passengers often spell them out."
)
DEFAULT_KEYWORDS = ["DemoAir", "boarding pass", "check-in", "booking reference"]


def transcribe_openai(client, audio_path, model=OPENAI_TRANSCRIBE_MODEL, prompt=None, keywords=None):
    """Convert an audio file to text and return the text.

    prompt:   free text with context about the recording (optional)
    keywords: words the model should expect to hear (optional)
    """
    path = Path(audio_path)
    if path.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError(f"Audio format {path.suffix} is not supported. Use one of: {sorted(SUPPORTED_FORMATS)}")
    size_mb = path.stat().st_size / (1024 * 1024)
    if size_mb > MAX_FILE_MB:
        raise ValueError(f"The audio file is {size_mb:.1f} MB. The limit is {MAX_FILE_MB} MB.")

    options = {}
    if prompt:
        options["prompt"] = prompt
    if keywords:
        # The Python SDK has no named parameter for keywords, so they go into extra_body
        options["extra_body"] = {"keywords": keywords}

    with open(path, "rb") as audio_file:
        result = client.audio.transcriptions.create(model=model, file=audio_file, **options)
    return result.text.strip()


# Loading Whisper takes several seconds, so I load it once and keep it here
_whisper_pipelines = {}


def load_local_whisper(model_name=LOCAL_WHISPER_MODEL):
    """Load a Whisper model from Hugging Face (downloaded the first time, then cached)."""
    if model_name not in _whisper_pipelines:
        import torch
        from transformers import pipeline

        use_gpu = torch.cuda.is_available()  # True on Colab, False on my laptop
        _whisper_pipelines[model_name] = pipeline(
            "automatic-speech-recognition",
            model=model_name,
            device="cuda:0" if use_gpu else "cpu",
            dtype=torch.float16 if use_gpu else torch.float32,
        )
    return _whisper_pipelines[model_name]


def transcribe_local(audio_path, model_name=LOCAL_WHISPER_MODEL):
    """Convert an audio file to text with Whisper on my own machine. No API, no cost per minute.

    Reading the audio file needs ffmpeg installed on the system.
    """
    path = Path(audio_path)
    if not path.exists():
        raise FileNotFoundError(f"Audio file not found: {path}")

    whisper = load_local_whisper(model_name)
    result = whisper(
        str(path),
        # Without these, Whisper guesses the language and may translate instead of transcribe
        generate_kwargs={"language": "english", "task": "transcribe"},
        chunk_length_s=30,  # Whisper hears 30 seconds at a time; longer recordings are cut into parts
    )
    return result["text"].strip()


def voice_message_text(client, audio_path, model=OPENAI_TRANSCRIBE_MODEL, backend="openai"):
    """Transcribe a voice message and mark it, so the assistant knows it can contain mistakes.

    backend: "openai" uses the API (client needed), "local" uses Whisper (client can be None)
    """
    if backend == "local":
        text = transcribe_local(audio_path)
    else:
        text = transcribe_openai(client, audio_path, model=model, prompt=DEFAULT_PROMPT, keywords=DEFAULT_KEYWORDS)
    return f"[Voice message] {text}"
