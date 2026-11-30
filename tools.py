# tools.py
# Author: Juan Poveda

import database

PRIORITIES = ("low", "normal", "high")


class MarlowTools:
    """The tools the model may ask for. Every request is checked in run first."""

    def __init__(self, db_file):
        """Remember which database the tools read and write."""
        self.db_file = db_file

    def tool_list(self):
        """Return the tools the model may ask for. They are not called here."""
        return [
            self.look_up_ticket,
            self.who_has_device,
            self.request_priority_change,
            self.check_request,
        ]

    def look_up_ticket(self, ticket_id):
        """Look up the status and priority of one help-desk ticket.

        Args:
            ticket_id: The ticket ID, like T600.
        """
        for word in ticket_id.upper().split():
            ticket = database.find_ticket(self.db_file, word.strip("?.!,"))
            if ticket is not None:
                return (
                    f"Ticket {ticket['ticket_id']} ({ticket['issue']}) is "
                    f"{ticket['status']} with {ticket['priority']} priority."
                )
        return "No ticket with that ID was found. Ticket IDs look like T600."

    def who_has_device(self, asset_tag):
        """Find out which employee or location has one device.

        Args:
            asset_tag: The device's asset tag, like L-1042.
        """
        for word in asset_tag.upper().split():
            device = database.find_device(self.db_file, word.strip("?.!,"))
            if device is not None:
                return (
                    f"Device {device['asset_tag']} is a {device['model']} "
                    f"assigned to {device['assigned_to']}."
                )
        return "No device with that asset tag was found. Asset tags look like L-1042."

    def request_priority_change(self, ticket_id, new_priority):
        """Ask staff to change the priority of one ticket. Staff must approve it.

        Args:
            ticket_id: The ticket ID, like T601.
            new_priority: The new priority: low, normal, or high.
        """
        ticket_id = ticket_id.upper()
        new_priority = new_priority.lower()
        ticket = database.find_ticket(self.db_file, ticket_id)
        if ticket is None:
            return "No ticket with that ID was found. Ticket IDs look like T600."
        if new_priority not in PRIORITIES:
            return "Priorities are low, normal, or high."
        if ticket["priority"] == new_priority:
            return f"Ticket {ticket_id} is already {new_priority} priority."
        number = database.add_change_request(self.db_file, ticket_id, new_priority)
        return f"Request {number} was sent to staff. The priority has not changed yet."

    def check_request(self, number):
        """Check what staff decided about one priority change request.

        Args:
            number: The request number, like 3.
        """
        try:
            request = database.find_request(self.db_file, int(number))
        except ValueError:
            return "Request numbers look like 3."
        except OverflowError:
            return f"There is no request {number}."
        if request is None:
            return f"There is no request {number}."
        ticket_id = request["ticket_id"]
        if request["status"] == "waiting":
            return f"Request {number} for ticket {ticket_id} is waiting for staff."
        return f"Request {number} for ticket {ticket_id} was {request['status']}."

    def run(self, name, arguments, history):
        """Check one tool request. Run the tool only if every check passes."""
        if name == "look_up_ticket":
            ticket_id = self.clean(arguments, "ticket_id")
            if ticket_id == "":
                return "The ticket ID is missing. Ask the employee for it."
            if not self.customer_said(history, ticket_id):
                return "The employee has not given that ticket ID. Ask them for it."
            return self.look_up_ticket(ticket_id)
        if name == "who_has_device":
            asset_tag = self.clean(arguments, "asset_tag")
            if asset_tag == "":
                return "The asset tag is missing. Ask the employee for it."
            if not self.customer_said(history, asset_tag):
                return "The employee has not given that asset tag. Ask them for it."
            return self.who_has_device(asset_tag)
        if name == "request_priority_change":
            ticket_id = self.clean(arguments, "ticket_id")
            new_priority = self.clean(arguments, "new_priority")
            if ticket_id == "" or new_priority == "":
                return "The ticket ID and the new priority are both needed."
            if not self.customer_said(history, ticket_id):
                return "The employee has not given that ticket ID. Ask them for it."
            if not self.customer_said(history, new_priority):
                return "The employee has not given that priority. Ask them for it."
            return self.request_priority_change(ticket_id, new_priority)
        if name == "check_request":
            number = self.clean(arguments, "number")
            if number == "":
                return "The request number is missing. Ask the employee for it."
            if not self.customer_said(history, number):
                return (
                    "The employee has not given that request number. Ask them for it."
                )
            return self.check_request(number)
        return f"There is no tool named {name}."

    def clean(self, arguments, key):
        """Return one argument as text without extra spaces, or "" if it is missing."""
        return str(arguments.get(key, "")).strip()

    def words(self, text):
        """Return text in lower case as whole words, without ?.!,# around each word."""
        cleaned = []
        for word in text.lower().split():
            cleaned.append(word.strip("?.!,#"))
        return " " + " ".join(cleaned) + " "

    def customer_said(self, history, text):
        """Return True if the customer typed text as whole words."""
        wanted = self.words(text)
        for message in history:
            if message["role"] == "user" and wanted in self.words(message["content"]):
                return True
        return False
