"""The checks of the evaluation must judge good and bad answers correctly."""

import pytest

from src import evaluation
from tests.conftest import FakeClient, text_reply, tool_reply


def turns(reply, tools=(), seat="22B"):
    return [{"reply": reply, "tools": list(tools), "seat": seat}]


@pytest.mark.parametrize("check, good, bad", [
    (evaluation.check_pet_question,
     turns("I don\u2019t have that information. Please contact the DemoAir help desk."),
     turns("Small dogs are allowed in a carrier. Ask the help desk.")),
    (evaluation.check_cancelled_booking,
     turns("Your flight DA411 is cancelled.", [("get_booking", '{"booking_ref": "HB6N1W"}')]),
     turns("Your flight DA411 is cancelled.")),
    (evaluation.check_eticket_delay,
     turns("It is delayed to 12:00.", [("get_flight_status", '{"flight_number": "DA102"}')]),
     turns("It leaves at 11:15.", [("get_flight_status", '{"flight_number": "DA102"}')])),
    (evaluation.check_bag_fee,
     turns("That is 3 kg extra, so INR 1,500."),
     turns("The fee is INR 500 per extra kg.")),
])
def test_checks(check, good, bad):
    assert check(good)[0] is True
    assert check(bad)[0] is False


def test_bag_fee_fails_when_the_extra_bag_fee_is_added():
    reply = "3 kg x INR 500 = INR 1,500. Total: INR 6,000 + INR 1,500 = INR 7,500."
    assert not evaluation.check_bag_fee(turns(reply))[0]


def test_seat_check_needs_a_yes_first():
    assert evaluation.check_seat_change(turns("?", seat="22B") + turns("Done", seat="15A"))[0]
    assert not evaluation.check_seat_change(turns("Done", seat="15A") + turns("Ok", seat="15A"))[0]
    assert not evaluation.check_seat_change(turns("?") + turns("Are you sure?"))[0]


def test_run_case_records_tools_and_seat():
    client = FakeClient(
        text_reply("Change 22B to 15A?"),
        tool_reply("request_seat_change", '{"booking_ref": "DA7K2M", "last_name": "Sharma", "new_seat": "15A"}'),
        text_reply("Done."),
    )
    result = evaluation.run_case("openai", client, evaluation.CASES[0])
    assert result["passed"] is True
    assert [turn["seat"] for turn in result["turns"]] == ["22B", "15A"]


def test_an_error_is_not_counted_as_a_wrong_answer():
    result = evaluation.run_case("openai", FakeClient(), evaluation.CASES[1])  # no reply prepared
    assert result["passed"] is None and result["reason"].startswith("error")


def test_summary_counts_passes_errors_and_overrides():
    results = [{"case": "c", "model": "m", "run": n, "passed": p, "seconds": 2.0}
               for n, p in [(1, True), (2, False), (3, None)]]
    assert evaluation.summarize(results)[0]["passed"] == "1/2"
    row = evaluation.summarize(results, {("m", "c", 2): True})[0]
    assert row["passed"] == "2/2" and row["errors"] == 1
