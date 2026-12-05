"""The four DemoAir support tools, the mock data they use and their descriptions for the model.

This is the code from notebook 02, moved into a module so that the next notebooks
and the Gradio app can import it. All data is fictional. Nothing here touches a real booking.
"""

import copy
import json
from pathlib import Path

# The data file sits in the data/ folder next to src/. Building the path from __file__
# means it works from a notebook, from app.py and from the tests.
DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "airline_data.json"

with open(DATA_PATH, encoding="utf-8") as f:
    ORIGINAL_DATA = json.load(f)

# The tools work on this in-memory copy, so a seat change never edits the JSON file.
airline_data = copy.deepcopy(ORIGINAL_DATA)


def reset_data():
    """Put the in-memory data back to the original JSON content.

    I empty and refill the same dictionary instead of creating a new one,
    so every module that imported `airline_data` still sees the fresh data.
    """
    airline_data.clear()
    airline_data.update(copy.deepcopy(ORIGINAL_DATA))


# ---------------------------------------------------------------- helpers

def _clean_code(value):
    """Turn inputs like ' da 102' or 'D A 7 K 2 M' into 'DA102' / 'DA7K2M'.

    This also helps with voice input, where a spelled-out code can arrive with spaces.
    """
    return str(value).replace(" ", "").strip().upper()


def _find_flight(flight_number):
    code = _clean_code(flight_number)
    for flight in airline_data["flights"]:
        if flight["flight_number"] == code:
            return flight
    return None


def _find_booking(booking_ref, last_name):
    ref = _clean_code(booking_ref)
    name = str(last_name).strip().lower()
    for booking in airline_data["bookings"]:
        if booking["booking_ref"] == ref and booking["last_name"].lower() == name:
            return booking
    return None


# ---------------------------------------------------------------- the four tools

def get_flight_status(flight_number):
    """Return today's status of one DemoAir flight."""
    flight = _find_flight(flight_number)
    if flight is None:
        return {"error": f"No DemoAir flight found with number {_clean_code(flight_number)}."}
    return flight


def check_seat_availability(flight_number, cabin_class):
    """Return the free seats for one cabin class on a flight."""
    flight = _find_flight(flight_number)
    if flight is None:
        return {"error": f"No DemoAir flight found with number {_clean_code(flight_number)}."}
    if flight["status"] == "Cancelled":
        return {"error": f"Flight {flight['flight_number']} is cancelled, so no seats can be selected."}

    cabin = str(cabin_class).strip().lower()
    if cabin not in ("economy", "business"):
        return {"error": "Cabin class must be 'economy' or 'business'."}

    seats = airline_data["available_seats"][flight["flight_number"]][cabin]
    return {
        "flight_number": flight["flight_number"],
        "cabin_class": cabin,
        "free_seats_count": len(seats),
        "free_seats": seats,
        "seat_layout": airline_data["seat_layout"][cabin],
    }


def get_booking(booking_ref, last_name):
    """Return booking details only when both the reference and the last name match."""
    booking = _find_booking(booking_ref, last_name)
    if booking is None:
        # The message does not say which of the two values was wrong, on purpose.
        return {"error": "No booking found with this booking reference and last name."}
    return booking


def request_seat_change(booking_ref, last_name, new_seat):
    """Move a passenger to another free seat in the same cabin (DEMO ONLY, in memory)."""
    booking = _find_booking(booking_ref, last_name)
    if booking is None:
        return {"error": "No booking found with this booking reference and last name."}

    flight = _find_flight(booking["flight_number"])
    if flight["status"] == "Cancelled":
        return {"error": f"Flight {flight['flight_number']} is cancelled, so the seat cannot be changed."}

    seat = _clean_code(new_seat)
    free_seats = airline_data["available_seats"][flight["flight_number"]][booking["cabin_class"]]
    if seat not in free_seats:
        return {"error": f"Seat {seat} is not free in {booking['cabin_class']} on {flight['flight_number']}."}

    # Swap: the new seat is taken, the old seat becomes free
    old_seat = booking["seat"]
    free_seats.remove(seat)
    free_seats.append(old_seat)
    booking["seat"] = seat

    return {
        "success": True,
        "booking_ref": booking["booking_ref"],
        "flight_number": flight["flight_number"],
        "old_seat": old_seat,
        "new_seat": seat,
        "note": "DEMO ONLY: this changed mock data in memory. No real reservation was changed.",
    }


# ---------------------------------------------------------------- descriptions for the model

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_flight_status",
            "description": "Get today's status of a DemoAir flight: departure and arrival times, delay, terminal, gate and status (On time, Delayed, Boarding, Cancelled).",
            "parameters": {
                "type": "object",
                "properties": {
                    "flight_number": {"type": "string", "description": "DemoAir flight number, for example DA102"},
                },
                "required": ["flight_number"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_seat_availability",
            "description": "List the free seats in one cabin class on a DemoAir flight. Also returns the seat layout, which says which letters are window and aisle seats.",
            "parameters": {
                "type": "object",
                "properties": {
                    "flight_number": {"type": "string", "description": "DemoAir flight number, for example DA410"},
                    "cabin_class": {"type": "string", "enum": ["economy", "business"]},
                },
                "required": ["flight_number", "cabin_class"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_booking",
            "description": "Look up a passenger's booking. Needs BOTH the 6-character booking reference and the passenger's last name. Ask the passenger for both if they are missing; never guess them.",
            "parameters": {
                "type": "object",
                "properties": {
                    "booking_ref": {"type": "string", "description": "6-character booking reference, for example DA7K2M"},
                    "last_name": {"type": "string", "description": "Passenger's last name as written in the booking"},
                },
                "required": ["booking_ref", "last_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "request_seat_change",
            "description": "Change the seat on an existing booking to another free seat in the same cabin. This is a demo action on mock data. Only call it after the passenger has clearly confirmed the exact new seat.",
            "parameters": {
                "type": "object",
                "properties": {
                    "booking_ref": {"type": "string", "description": "6-character booking reference"},
                    "last_name": {"type": "string", "description": "Passenger's last name"},
                    "new_seat": {"type": "string", "description": "The new seat, for example 15A"},
                },
                "required": ["booking_ref", "last_name", "new_seat"],
            },
        },
    },
]

# Maps the tool name that the model sends to the real Python function
TOOL_FUNCTIONS = {
    "get_flight_status": get_flight_status,
    "check_seat_availability": check_seat_availability,
    "get_booking": get_booking,
    "request_seat_change": request_seat_change,
}


def run_tool(tool_call, verbose=True):
    """Run the Python function the model asked for and return the result as a JSON string.

    Problems on the model side (unknown tool, broken JSON, wrong arguments) become an
    error dictionary, so the loop never crashes and the model can correct itself.
    """
    name = tool_call.function.name
    try:
        args = json.loads(tool_call.function.arguments or "{}")
        function = TOOL_FUNCTIONS[name]
        result = function(**args)
    except KeyError:
        result = {"error": f"Unknown tool: {name}"}
    except json.JSONDecodeError:
        result = {"error": "The tool arguments were not valid JSON."}
    except TypeError as e:  # wrong or missing arguments
        result = {"error": f"Wrong arguments for {name}: {e}"}

    if verbose:
        print(f"  [tool] {name}({tool_call.function.arguments}) -> {json.dumps(result)[:150]}")
    return json.dumps(result)
