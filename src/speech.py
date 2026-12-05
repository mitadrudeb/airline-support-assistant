"""Speech-to-text with the OpenAI transcription API.

The local Whisper version for the open-source approach is added in notebook 04.
"""

from pathlib import Path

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


def transcribe_openai(client, audio_path, model="gpt-transcribe", prompt=None, keywords=None):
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


def voice_message_text(client, audio_path, model="gpt-transcribe"):
    """Transcribe a voice message and mark it, so the assistant knows it can contain mistakes."""
    text = transcribe_openai(client, audio_path, model=model, prompt=DEFAULT_PROMPT, keywords=DEFAULT_KEYWORDS)
    return f"[Voice message] {text}"
