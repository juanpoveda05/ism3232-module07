# database.py
# Author: Juan Poveda

import sqlite3


def query_all(db_file, sql, values=()):
    """Run a SELECT and return every row as a dictionary."""
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(sql, values).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def query_one(db_file, sql, values=()):
    """Run a SELECT and return the first row as a dictionary, or None."""
    rows = query_all(db_file, sql, values)
    if rows == []:
        return None
    return rows[0]


def change(db_file, sql, values=()):
    """Run an INSERT or UPDATE, save it, and return the ID of the last row inserted."""
    conn = sqlite3.connect(db_file)
    cursor = conn.execute(sql, values)
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id


def create_tables(db_file):
    """Create the tables and the sample rows, unless they are already there."""
    with open("schema.sql") as f:
        script = f.read()
    conn = sqlite3.connect(db_file)
    conn.executescript(script)
    conn.commit()
    conn.close()


def find_ticket(db_file, ticket_id):
    """Return one ticket, or None if there is no ticket with exactly this ID."""
    return query_one(db_file, "SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,))


def find_device(db_file, asset_tag):
    """Return one device, or None if there is no device with exactly this tag."""
    return query_one(db_file, "SELECT * FROM devices WHERE asset_tag = ?", (asset_tag,))


def add_change_request(db_file, ticket_id, new_value):
    """File a priority change for staff to review, and return its number."""
    return change(
        db_file,
        "INSERT INTO change_requests (ticket_id, new_value) VALUES (?, ?)",
        (ticket_id, new_value),
    )


def find_request(db_file, number):
    """Return one change request, or None if there is no request with this number."""
    return query_one(
        db_file, "SELECT * FROM change_requests WHERE number = ?", (number,)
    )


def waiting_requests(db_file):
    """Return every change request staff have not approved or rejected yet."""
    return query_all(
        db_file,
        "SELECT * FROM change_requests WHERE status = ? ORDER BY number",
        ("waiting",),
    )


def approve_request(db_file, number):
    """Set the ticket's priority to the requested value, then mark it approved."""
    request = find_request(db_file, number)
    if request is None:
        return f"There is no request {number}."
    if request["status"] != "waiting":
        return f"Request {number} is already {request['status']}."
    change(
        db_file,
        "UPDATE tickets SET priority = ? WHERE ticket_id = ?",
        (request["new_value"], request["ticket_id"]),
    )
    change(
        db_file,
        "UPDATE change_requests SET status = ? WHERE number = ?",
        ("approved", number),
    )
    return f"Request {number} approved."


def reject_request(db_file, number):
    """Mark a request rejected. The ticket stays as it is."""
    request = find_request(db_file, number)
    if request is None:
        return f"There is no request {number}."
    if request["status"] != "waiting":
        return f"Request {number} is already {request['status']}."
    change(
        db_file,
        "UPDATE change_requests SET status = ? WHERE number = ?",
        ("rejected", number),
    )
    return f"Request {number} rejected."


def all_tickets(db_file):
    """Return every ticket, in ticket ID order."""
    return query_all(db_file, "SELECT * FROM tickets ORDER BY ticket_id")


def status_report(db_file):
    """Return how many tickets have each status."""
    sql = "SELECT status, COUNT(*) AS tickets FROM tickets GROUP BY status ORDER BY status"
    return query_all(db_file, sql)


def set_ticket_status(db_file, ticket_id, status):
    """Set one ticket's status."""
    change(
        db_file,
        "UPDATE tickets SET status = ? WHERE ticket_id = ?",
        (status, ticket_id),
    )


def ticket_ids(db_file):
    """Return every ticket ID, in order, for the Staff tab's dropdown."""
    rows = query_all(db_file, "SELECT ticket_id FROM tickets ORDER BY ticket_id")
    return [row["ticket_id"] for row in rows]


def reset_database(db_file):
    """Delete all three tables, then build them again from schema.sql."""
    conn = sqlite3.connect(db_file)
    conn.execute("DROP TABLE IF EXISTS change_requests")
    conn.execute("DROP TABLE IF EXISTS devices")
    conn.execute("DROP TABLE IF EXISTS tickets")
    conn.commit()
    conn.close()
    create_tables(db_file)
