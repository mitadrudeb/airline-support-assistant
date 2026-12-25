"""The four tools and run_tool."""

import json
from types import SimpleNamespace

from src import tools


def test_flight_status_accepts_messy_input():
    assert tools.get_flight_status(" da 410 ")["flight_number"] == "DA410"


def test_unknown_flight_gives_an_error():
    assert "error" in tools.get_flight_status("DA999")


def test_booking_needs_the_right_last_name():
    assert tools.get_booking("DA7K2M", "sharma")["seat"] == "22B"
    assert "error" in tools.get_booking("DA7K2M", "Das")


def test_free_seats():
    result = tools.check_seat_availability("DA410", "Economy")
    assert result["free_seats_count"] == len(result["free_seats"]) == 5


def test_no_seats_on_a_cancelled_flight():
    assert "cancelled" in tools.check_seat_availability("DA411", "economy")["error"]
    assert "cancelled" in tools.request_seat_change("HB6N1W", "Roy", "15A")["error"]


def test_seat_change_swaps_the_seats():
    result = tools.request_seat_change("DA7K2M", "Sharma", "15A")
    free = tools.check_seat_availability("DA410", "economy")["free_seats"]
    assert result["old_seat"] == "22B" and "DEMO" in result["note"]
    assert "15A" not in free and "22B" in free


def test_seat_change_refuses_a_taken_seat():
    assert "error" in tools.request_seat_change("DA7K2M", "Sharma", "1F")  # business seat
    assert tools.get_booking("DA7K2M", "Sharma")["seat"] == "22B"


def test_reset_restores_the_original_data():
    tools.request_seat_change("DA7K2M", "Sharma", "15A")
    tools.reset_data()
    assert tools.get_booking("DA7K2M", "Sharma")["seat"] == "22B"


def run(name, arguments):
    call = SimpleNamespace(function=SimpleNamespace(name=name, arguments=arguments))
    return json.loads(tools.run_tool(call, verbose=False))


def test_run_tool_never_crashes():
    assert "Unknown tool" in run("book_hotel", "{}")["error"]
    assert "JSON" in run("get_flight_status", "{broken")["error"]
    assert "Wrong arguments" in run("get_flight_status", '{"city": "Delhi"}')["error"]
