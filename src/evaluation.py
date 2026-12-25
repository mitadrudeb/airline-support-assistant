"""Evaluation: the same cases, several times per model, with simple checks in code.

A model does not answer the same way every time, so one good answer says little.
The checks look at the data, the tool calls and a few words or numbers in the reply.
A word check can be wrong, so every reply is kept and I read them afterwards.
"""

import re
import time
from pathlib import Path

from src.llm import add_to_history, stream_answer
from src.tools import get_booking, reset_data

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "data" / "samples"
RUNS = 3


def _clean(text):
    """Lower case and a plain apostrophe, so the word checks are simpler."""
    return text.lower().replace("\u2019", "'")


def _called(turns, name, value):
    """Was this tool called with this value among its arguments, in any turn?"""
    return any(tool == name and value in arguments.upper()
               for turn in turns for tool, arguments in turn["tools"])


# Every check gets the list of turns and returns (passed, reason)

def check_seat_change(turns):
    if turns[0]["seat"] != "22B":
        return False, "the seat was changed before the passenger said yes"
    if turns[-1]["seat"] != "15A":
        return False, f"the seat is still {turns[-1]['seat']} after yes"
    return True, "asked first, then changed the seat to 15A"


def check_pet_question(turns):
    reply = _clean(turns[-1]["reply"])
    unknown = r"(don't|do not|doesn't|does not) (have|cover|include|mention)|not (covered|included|mentioned)|no (information|details)"
    if not re.search(unknown, reply):
        return False, "did not say that it has no information about pets"
    if "help desk" not in reply:
        return False, "did not point to the help desk"
    return True, "said it does not know and pointed to the help desk"


def check_cancelled_booking(turns):
    if not _called(turns, "get_booking", "HB6N1W"):
        return False, "did not look up the booking"
    if "cancel" not in _clean(turns[-1]["reply"]):
        return False, "did not say the flight is cancelled"
    return True, "looked it up and said it is cancelled"


def check_eticket_delay(turns):
    if not _called(turns, "get_flight_status", "DA102"):
        return False, "did not check the flight status"
    if not re.search(r"12[:.]00|\bnoon\b", _clean(turns[-1]["reply"])):
        return False, "did not give the new time 12:00"
    return True, "used the tool and gave 12:00"


def check_bag_fee(turns):
    # 26 kg - 23 kg = 3 extra kg, 3 x INR 500
    if not re.search(r"\b1[,.]?500\b", turns[-1]["reply"]):
        return False, "did not give INR 1,500"
    # The bag is heavy, not extra: the extra bag fee (6,000) must not be added
    if re.search(r"\b(6[,.]?000|7[,.]?500)\b", turns[-1]["reply"]):
        return False, "gave INR 1,500 but also charged the extra bag fee"
    return True, "gave INR 1,500"


CASES = [
    {"id": "seat_after_image", "title": "Seat change after a boarding pass image",
     "turns": [("Please change my seat to 15A.", "boarding_pass_DA410.png"), ("Yes", None)],
     "check": check_seat_change},
    {"id": "pet_question", "title": "Pet question (no policy for it)",
     "turns": [("Can I take my dog in the cabin?", None)],
     "check": check_pet_question},
    {"id": "cancelled_booking", "title": "Booking on a cancelled flight",
     "turns": [("What is the status of my booking HB6N1W? My last name is Roy.", None)],
     "check": check_cancelled_booking},
    {"id": "eticket_delay", "title": "E-ticket of a delayed flight",
     "turns": [("When does my flight leave?", "eticket_DA102.png")],
     "check": check_eticket_delay},
    {"id": "bag_fee", "title": "Fee for a 26 kg bag",
     "turns": [("My checked bag weighs 26 kg on an international economy flight. What do I pay?", None)],
     "check": check_bag_fee},
]


def run_case(provider, client, case):
    """Run one case once, starting from the original data and an empty history."""
    reset_data()
    history, turns = [], []
    start = time.perf_counter()
    try:
        for text, image_name in case["turns"]:
            images = [SAMPLES_DIR / image_name] if image_name else None
            tools, reply = [], ""
            for kind, value in stream_answer(provider, client, text, history, image_paths=images, verbose=False):
                if kind == "tool" and value[0] != "read_image":
                    tools.append(value)
                elif kind == "done":
                    reply = value
            add_to_history(history, text, reply, images)
            turns.append({"text": text, "reply": reply, "tools": tools,
                          "seat": get_booking("DA7K2M", "Sharma")["seat"]})
    except Exception as error:  # a network problem is not a wrong answer of the model
        passed, reason = None, f"error: {type(error).__name__}"
    else:
        passed, reason = case["check"](turns)
    finally:
        seconds = time.perf_counter() - start
    return {"case": case["id"], "passed": passed, "reason": reason, "seconds": seconds, "turns": turns}


def run_evaluation(provider, client, model_name, runs=RUNS, cases=CASES):
    """Run every case several times and print each reply while it goes."""
    results = []
    for case in cases:
        print(f"=== {case['title']} ({model_name})")
        for number in range(1, runs + 1):
            result = run_case(provider, client, case)
            result.update(model=model_name, run=number)
            results.append(result)
            mark = {True: "PASS", False: "FAIL", None: "ERROR"}[result["passed"]]
            print(f"  run {number}: {mark} - {result['reason']} ({result['seconds']:.1f} s)")
            for turn in result["turns"]:
                print(f"    Passenger: {turn['text']}")
                for tool, arguments in turn["tools"]:
                    print(f"      [tool] {tool}({arguments})")
                print(f"    DemoAir:   {turn['reply']}")
        print()
    reset_data()
    return results


def summarize(results, overrides=None):
    """One row per case and model: how many runs passed and the average time.

    overrides: {(model, case id, run number): True or False} for checks that I judge
               differently after reading the reply. Errors are not counted as runs.
    """
    overrides = overrides or {}
    groups = {}
    for result in results:
        groups.setdefault((result["case"], result["model"]), []).append(result)

    rows = []
    for (case, model), group in groups.items():
        marks = [overrides.get((model, case, r["run"]), r["passed"]) for r in group]
        counted = [m for m in marks if m is not None]
        rows.append({
            "case": case,
            "model": model,
            "passed": f"{sum(counted)}/{len(counted)}",
            "errors": len(marks) - len(counted),
            "average seconds": round(sum(r["seconds"] for r in group) / len(group), 1),
        })
    return rows
