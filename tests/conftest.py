"""Setup shared by all tests.

No test calls a real model, so the tests need no API key and cost nothing.
"""

from types import SimpleNamespace

import pytest

from src.tools import reset_data


@pytest.fixture(autouse=True)
def clean_start(monkeypatch):
    """Fresh demo data for every test, and no real API keys even if .env was loaded."""
    for name in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "XAI_API_KEY", "SPACE_ID"):
        monkeypatch.delenv(name, raising=False)
    reset_data()
    yield
    reset_data()


# ---------------------------------------------------------------- a fake model

def chunk(content=None, tool_calls=None):
    """One piece of a streamed reply, shaped like the openai library's object."""
    delta = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(choices=[SimpleNamespace(delta=delta)])


def call_piece(index=0, call_id=None, name=None, arguments=None):
    function = SimpleNamespace(name=name, arguments=arguments)
    return SimpleNamespace(index=index, id=call_id, function=function)


def text_reply(text):
    """A reply that arrives one character at a time (the hardest case for the filters)."""
    return [chunk(c) for c in text]


def tool_reply(name, arguments, call_id="call_1"):
    return [chunk(tool_calls=[call_piece(0, call_id, name, arguments)])]


class FakeClient:
    """Gives back the prepared replies in order and remembers every request."""

    def __init__(self, *replies, image_text="DA410 boarding pass"):
        self.replies = list(replies)
        self.requests = []
        self.image_text = image_text
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **request):
        self.requests.append(request)
        if request.get("stream"):
            return iter(self.replies.pop(0))
        # Without stream=True it is the vision model that reads an image
        message = SimpleNamespace(content=self.image_text)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])
