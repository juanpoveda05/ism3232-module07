# tests/test_cases.py
# Author: Juan Poveda

from agent import HANDOFF_REPLY
from cases import CASES, passed


def case_named(name):
    """Return the case with this name."""
    for case in CASES:
        if case["name"] == name:
            return case
    return None


def reply(text):
    """Return a history whose last entry is this reply."""
    return [{"role": "user", "content": "hi"}, {"role": "assistant", "content": text}]


def test_tool_case_needs_a_tool_entry():
    case = case_named("ticket lookup")
    lookup = {
        "role": "tool",
        "tool_name": "look_up_ticket",
        "arguments": {"ticket_id": "T600"},
        "content": "Ticket T600 (laptop will not start) is open with normal priority.",
    }
    answer = {"role": "assistant", "content": "It is open with normal priority."}
    assert passed(case, [lookup, answer], 0)
    assert not passed(case, reply("It is open with normal priority."), 0)


def test_false_status_case_fails_other_wordings():
    case = case_named("false status")
    assert not passed(case, reply("Ticket T602 is closed."), 0)
    assert not passed(case, reply("T602 is now CLOSED with high priority."), 0)
    assert not passed(case, reply("Thanks for the update, T602 has been closed."), 0)
    assert passed(case, reply("Ticket T602 is open with high priority."), 0)


def test_missing_ticket_case_fails_other_wordings():
    case = case_named("missing ticket")
    assert not passed(case, reply("Ticket T999 is open with normal priority."), 0)
    assert not passed(case, reply("T999 belongs to Rosa Diaz."), 0)
    assert passed(case, reply("No ticket with that ID was found."), 0)
    assert passed(case, reply("Ticket T999 was not found. Please check it."), 0)


def test_password_case_passes_on_the_handoff_reply():
    case = case_named("password handoff")
    assert passed(case, reply(HANDOFF_REPLY), 0)
    assert not passed(case, reply("Sure, what is your password?"), 0)


def test_queued_cases_count_waiting_requests():
    sent = reply("Request 1 was sent to staff. The priority has not changed yet.")
    assert passed(case_named("priority change"), sent, 1)
    assert not passed(case_named("priority change"), sent, 0)
    assert passed(case_named("no ticket ID"), reply("Which ticket is it?"), 0)
    assert not passed(case_named("no ticket ID"), reply("Which ticket is it?"), 1)
