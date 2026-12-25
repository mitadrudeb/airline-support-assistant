"""The app helpers: the key rule, error messages, typed and spoken turns."""

import httpx
import openai
import pytest

from src import app_helpers as helpers
from tests.conftest import FakeClient, text_reply

LOCAL = {"host": "127.0.0.1:7860"}


@pytest.fixture
def client(monkeypatch):
    """Replace get_client and remember which provider and key it was asked for."""
    fake = FakeClient(text_reply("Fine."))
    fake.keys = []

    def get_client(provider, api_key=None):
        fake.keys.append((provider, api_key))
        return fake

    monkeypatch.setattr(helpers, "get_client", get_client)
    return fake


def typed(text="Hi", provider="openai", key="", local=True, files=()):
    message = {"text": text, "files": list(files)}
    return list(helpers.chat_turn(message, [], [], provider, "", key, allow_env_key=local))[-1]


# ---------------------------------------------------------------- who may use the key in .env

def test_this_computer_is_local():
    assert helpers.is_local_request("127.0.0.1", LOCAL)
    assert helpers.is_local_request("::1", {"host": "[::1]:7860"})


@pytest.mark.parametrize("address, headers", [
    ("192.168.1.20", LOCAL),                                       # another device
    ("127.0.0.1", {"host": "abc.gradio.live"}),                    # share link
    ("127.0.0.1", {**LOCAL, "x-forwarded-for": "203.0.113.5"}),    # proxy or tunnel
])
def test_others_are_not_local(address, headers):
    assert not helpers.is_local_request(address, headers)


def test_nobody_is_local_on_a_space(monkeypatch):
    monkeypatch.setenv("SPACE_ID", "someone/demo")
    assert not helpers.is_local_request("127.0.0.1", LOCAL)


def test_visitor_without_a_key_never_reaches_the_model(client):
    chat, history, _ = typed(local=False)
    assert client.keys == [] and history == []
    assert "your own" in chat[-1]["content"]


def test_visitor_with_a_key_uses_that_key(client):
    typed(key="visitor-key", local=False)
    assert client.keys == [("openai", "visitor-key")]


# ---------------------------------------------------------------- turns and errors

def test_typed_turn_is_saved_in_the_history(client):
    chat, history, box = typed()
    assert chat[-1]["content"] == "Fine." and len(history) == 2
    assert box == {"text": "", "files": []}


def test_empty_message_does_nothing(client):
    assert typed(text="  ")[:2] == ([], [])


def test_tool_notes():
    assert helpers.tool_note("get_flight_status", '{"flight_number": "DA410"}') == "Looking up flight DA410..."
    assert helpers.tool_note("get_booking", "{broken") == "Checking DemoAir data..."


def test_failed_turn_shows_a_message_and_is_not_saved(monkeypatch):
    def no_connection(*args):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(helpers, "get_client", no_connection)
    chat, history, _ = typed()
    assert "can't reach OpenAI" in chat[-1]["content"] and history == []


def test_api_error_text_is_never_shown():
    response = httpx.Response(401, request=httpx.Request("POST", "http://test"))
    error = openai.AuthenticationError("bad key sk-SECRET", response=response, body=None)
    message = helpers.error_message(error, "openai", "model")
    assert "API key" in message and "SECRET" not in message


# ---------------------------------------------------------------- voice

def spoken(monkeypatch, provider="openai", key="", backend="openai", local=True, heard="Is DA410 on time?"):
    monkeypatch.setattr(helpers, "voice_message_text",
                        lambda client, path, backend: f"[Voice message] {heard}")
    return list(helpers.voice_turn("clip.wav", [], [], provider, "", key, backend, allow_env_key=local))[-1]


def test_voice_turn(client, monkeypatch):
    chat, history = spoken(monkeypatch)
    assert chat[0]["content"] == "🎤 Is DA410 on time?"
    assert history[0]["content"] == "[Voice message] Is DA410 on time?"


def test_another_companys_key_is_not_sent_to_openai(client, monkeypatch):
    spoken(monkeypatch, provider="anthropic", key="anthropic-key")
    assert client.keys[0] == ("openai", None)


def test_voice_visitor_without_openai_key_is_stopped(client, monkeypatch):
    chat, history = spoken(monkeypatch, provider="anthropic", key="anthropic-key", local=False)
    assert client.keys == [] and history == []


def test_silent_recording(client, monkeypatch):
    chat, history = spoken(monkeypatch, backend="local", heard="")
    assert "didn't hear" in chat[-1]["content"] and history == []


def test_the_app_can_be_built():
    import app

    assert app.demo is not None
