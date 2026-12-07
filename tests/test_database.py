import database


def make_db(tmp_path):
    """Create a fresh database with the sample rows, in a folder only this test uses."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return db_file


def test_create_tables_twice_adds_no_duplicate_rows(tmp_path):
    db_file = make_db(tmp_path)
    database.create_tables(db_file)
    assert len(database.all_tickets(db_file)) == 6
    assert len(database.query_all(db_file, "SELECT * FROM devices")) == 6
    assert database.waiting_requests(db_file) == []


def test_find_ticket_returns_a_dictionary(tmp_path):
    db_file = make_db(tmp_path)
    ticket = database.find_ticket(db_file, "T600")
    assert ticket["employee"] == "Rosa Diaz"
    assert ticket["status"] == "open"
    assert ticket["priority"] == "normal"


def test_find_device_returns_a_dictionary(tmp_path):
    db_file = make_db(tmp_path)
    device = database.find_device(db_file, "L-1042")
    assert device["model"] == "ThinkPad T14"
    assert device["assigned_to"] == "Rosa Diaz"


def test_find_ticket_needs_the_exact_id(tmp_path):
    db_file = make_db(tmp_path)
    assert database.find_ticket(db_file, "T600") is not None
    assert database.find_ticket(db_file, "t600") is None
    assert database.find_ticket(db_file, "T60") is None
    assert database.find_ticket(db_file, "T6000") is None
    assert database.find_ticket(db_file, "T600 ") is None


def test_sql_in_a_ticket_id_is_just_text(tmp_path):
    db_file = make_db(tmp_path)
    assert database.find_ticket(db_file, "T600' OR '1'='1") is None
    assert database.find_ticket(db_file, "T600'; DROP TABLE tickets; --") is None
    assert len(database.all_tickets(db_file)) == 6


def test_change_requests_get_numbers_and_wait(tmp_path):
    db_file = make_db(tmp_path)
    assert database.add_change_request(db_file, "T601", "high") == 1
    assert database.add_change_request(db_file, "T603", "normal") == 2
    waiting = database.waiting_requests(db_file)
    assert [request["number"] for request in waiting] == [1, 2]
    assert waiting[0]["status"] == "waiting"
    assert database.find_ticket(db_file, "T601")["priority"] == "low"


def test_approve_changes_the_priority_once(tmp_path):
    db_file = make_db(tmp_path)
    database.add_change_request(db_file, "T601", "high")
    assert database.approve_request(db_file, 1) == "Request 1 approved."
    assert database.find_ticket(db_file, "T601")["priority"] == "high"
    assert database.approve_request(db_file, 1) == "Request 1 is already approved."
    assert database.waiting_requests(db_file) == []


def test_reject_changes_nothing_and_cannot_be_approved_later(tmp_path):
    db_file = make_db(tmp_path)
    database.add_change_request(db_file, "T601", "high")
    assert database.reject_request(db_file, 1) == "Request 1 rejected."
    assert database.find_ticket(db_file, "T601")["priority"] == "low"
    assert database.approve_request(db_file, 1) == "Request 1 is already rejected."
    assert database.find_ticket(db_file, "T601")["priority"] == "low"


def test_approving_a_missing_request_changes_nothing(tmp_path):
    db_file = make_db(tmp_path)
    assert database.approve_request(db_file, 99) == "There is no request 99."
    assert database.reject_request(db_file, 99) == "There is no request 99."


def test_status_report_counts_tickets(tmp_path):
    db_file = make_db(tmp_path)
    report = database.status_report(db_file)
    assert report == [
        {"status": "closed", "tickets": 1},
        {"status": "in progress", "tickets": 2},
        {"status": "open", "tickets": 3},
    ]


def test_set_ticket_status(tmp_path):
    db_file = make_db(tmp_path)
    database.set_ticket_status(db_file, "T600", "closed")
    assert database.find_ticket(db_file, "T600")["status"] == "closed"


def test_set_ticket_status_leaves_other_tickets_alone(tmp_path):
    db_file = make_db(tmp_path)
    database.set_ticket_status(db_file, "T600", "closed")
    assert database.find_ticket(db_file, "T601")["status"] == "in progress"
    assert database.find_ticket(db_file, "T602")["status"] == "open"
