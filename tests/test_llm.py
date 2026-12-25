"""The chat loop, streaming, history and the providers."""

import pytest

from src import llm
from tests.conftest import FakeClient, call_piece, chunk, text_reply, tool_reply


def events(client, **kwargs):
    return list(llm.stream_chat_with_tools(client, "model", "Hi", [], verbose=False, **kwargs))


def shown_texts(all_events):
    return [value for kind, value in all_events if kind == "text"]


def test_answer_streams_and_ends_with_done():
    result = events(FakeClient(text_reply("Hello there.")))
    assert shown_texts(result)[0] == "H"
    assert result[-1] == ("done", "Hello there.")


@pytest.mark.parametrize("raw", ["<think>secret</think>On time.", "<think>secret"])
def test_thinking_is_never_shown(raw):
    result = events(FakeClient(text_reply(raw)))
    assert all("secret" not in str(value) and "<" not in str(value) for _, value in result)


def test_hold_text_shows_nothing_before_the_end():
    # Only the closing tag: this cannot be seen early, so the whole reply is held back
    result = events(FakeClient(text_reply("secret</think>Answer.")), hold_text=True)
    assert shown_texts(result) == [] and result[-1] == ("done", "Answer.")


def test_less_than_sign_is_not_mistaken_for_a_tag():
    assert events(FakeClient(text_reply("Bags < 7 kg.")))[-1] == ("done", "Bags < 7 kg.")


def test_tool_call_that_arrives_in_pieces():
    first = [chunk(tool_calls=[call_piece(0, "a", "get_flight_status", '{"flight_')]),
             chunk(tool_calls=[call_piece(0, arguments='number": "DA410"}')])]
    client = FakeClient(first, text_reply("On time."))
    result = events(client)

    assert ("tool", ("get_flight_status", '{"flight_number": "DA410"}')) in result
    tool_message = client.requests[1]["messages"][-1]
    assert tool_message["tool_call_id"] == "a" and "DA410" in tool_message["content"]


def test_two_calls_with_the_same_index_stay_separate():
    calls = []
    llm.add_tool_call_piece(calls, call_piece(0, "a", "get_flight_status", "{}"))
    llm.add_tool_call_piece(calls, call_piece(0, "b", "get_booking", "{}"))
    assert [c["id"] for c in calls] == ["a", "b"]


def test_endless_tool_calls_stop():
    again = tool_reply("get_flight_status", '{"flight_number": "DA410"}')
    client = FakeClient(*[again] * llm.MAX_TOOL_ROUNDS)
    assert events(client)[-1][1].startswith("Sorry")
    assert len(client.requests) == llm.MAX_TOOL_ROUNDS


def test_history_keeps_a_note_instead_of_the_image():
    history = []
    llm.add_to_history(history, "Look", "Fine.", ["/tmp/pass.png"])
    assert history[0]["content"] == "Look\n[Passenger attached an image: pass.png]"
    assert history[1] == {"role": "assistant", "content": "Fine."}


def test_old_messages_are_trimmed():
    assert len(llm.trim_history([{}] * 50)) == llm.MAX_HISTORY_MESSAGES


def test_ollama_reads_the_image_in_a_separate_step():
    image = "data/samples/boarding_pass_DA410.png"
    client = FakeClient(text_reply("Fine."))
    llm.answer("ollama", client, "Look", [], image_paths=[image], verbose=False)

    assert client.requests[0]["model"] == "gemma3:4b" and "tools" not in client.requests[0]
    assert "[Text read from the attached image]" in client.requests[1]["messages"][-1]["content"]


def test_a_different_model_name_is_used():
    client = FakeClient(text_reply("Hi."))
    llm.answer("openai", client, "Hi", [], verbose=False, model="other-model")
    assert client.requests[0]["model"] == "other-model"


def test_missing_key_gives_a_clear_error():
    with pytest.raises(ValueError, match="No API key"):
        llm.get_client("openai")
