import database
from tools import MarlowTools


def make_tools(tmp_path):
    """Build tools over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return MarlowTools(db_file)


def customer(text):
    """Build a history that holds one customer message."""
    return [{"role": "user", "content": text}]


def test_lookup_finds_the_ticket_id_inside_a_sentence(tmp_path):
    tools = make_tools(tmp_path)
    question = "What is happening with ticket T600?"
    reply = tools.run("look_up_ticket", {"ticket_id": question}, customer(question))
    assert reply == "Ticket T600 (laptop will not start) is open with normal priority."


def test_device_lookup_finds_the_asset_tag_inside_a_sentence(tmp_path):
    tools = make_tools(tmp_path)
    question = "Who has laptop L-1042?"
    reply = tools.run("who_has_device", {"asset_tag": question}, customer(question))
    assert reply == "Device L-1042 is a ThinkPad T14 assigned to Rosa Diaz."


def test_priority_change_waits_for_staff(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Please raise ticket T601 to high priority.")
    reply = tools.run(
        "request_priority_change",
        {"ticket_id": "T601", "new_priority": "high"},
        history,
    )
    assert reply == "Request 1 was sent to staff. The priority has not changed yet."
    assert database.find_ticket(tools.db_file, "T601")["priority"] == "low"
    assert len(database.waiting_requests(tools.db_file)) == 1


def test_unknown_tool_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run("close_ticket", {"ticket_id": "T600"}, customer("Close T600"))
    assert reply == "There is no tool named close_ticket."


def test_missing_ticket_id_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run("look_up_ticket", {}, customer("What is my ticket doing?"))
    assert "The ticket ID is missing" in reply


def test_made_up_ticket_id_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("What is happening with T600?")
    reply = tools.run("look_up_ticket", {"ticket_id": "T601"}, history)
    assert "has not given that ticket ID" in reply


def test_priority_the_employee_never_typed_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "request_priority_change",
        {"ticket_id": "T601", "new_priority": "high"},
        customer("Can you change ticket T601?"),
    )
    assert "has not given that priority" in reply
    assert database.waiting_requests(tools.db_file) == []


def test_unknown_priority_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run(
        "request_priority_change",
        {"ticket_id": "T601", "new_priority": "urgent"},
        customer("Please make T601 urgent."),
    )
    assert reply == "Priorities are low, normal, or high."
    assert database.waiting_requests(tools.db_file) == []


def test_check_request_says_it_is_waiting(tmp_path):
    tools = make_tools(tmp_path)
    database.add_change_request(tools.db_file, "T601", "high")
    history = customer("What happened to request 1?")
    reply = tools.run("check_request", {"number": "1"}, history)
    assert reply == "Request 1 for ticket T601 is waiting for staff."
