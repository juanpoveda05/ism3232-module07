import database
from agent import SupportChatbot
from fake_model import FakeModel
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from tools import MarlowTools


class SilentModel:
    """A model that never has an answer. It stands in for Ollama being switched off."""

    def decide(self, instructions, history, tools):
        return None


def make_bot(tmp_path, model):
    """Build a chatbot over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return SupportChatbot("Marlow IT", "Be helpful.", MarlowTools(db_file), model)


def ask_for_tool(name, arguments):
    """Build the decision a model returns when it wants a tool."""
    return {"tool": name, "arguments": arguments}


def test_model_chosen_lookup_answers_from_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool("look_up_ticket", {"ticket_id": "T601"}),
            {"text": "Your printer ticket is still being worked on."},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("Has ticket T601 been fixed yet?")
    expected = "Ticket T601 (printer jam) is in progress with low priority."
    assert bot.history[1]["content"] == expected


def test_made_up_priority_never_reaches_the_database(tmp_path):
    model = FakeModel(
        [
            ask_for_tool(
                "request_priority_change",
                {"ticket_id": "T601", "new_priority": "high"},
            ),
            {"text": "What priority should it be?"},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("Please change the priority on ticket T601")
    assert database.waiting_requests(bot.tools.db_file) == []


def test_priority_change_waits_for_staff(tmp_path):
    model = FakeModel(
        [
            ask_for_tool(
                "request_priority_change",
                {"ticket_id": "T601", "new_priority": "high"},
            ),
            {"text": "Sent to staff."},
        ]
    )
    bot = make_bot(tmp_path, model)
    bot.respond("Please raise ticket T601 to high priority.")
    assert len(database.waiting_requests(bot.tools.db_file)) == 1
    assert database.find_ticket(bot.tools.db_file, "T601")["priority"] == "low"


def test_password_message_never_reaches_the_model(tmp_path):
    bot = make_bot(tmp_path, FakeModel([]))
    reply = bot.respond("My password is abc123, can you reset it?")
    assert "help desk staff" in reply
    assert bot.history == [{"role": "assistant", "content": reply}]


def test_safe_reply_when_the_model_has_no_answer(tmp_path):
    bot = make_bot(tmp_path, SilentModel())
    assert "try again" in bot.respond("hello")


def test_lookups_keep_working_when_the_model_is_down(tmp_path):
    bot = make_bot(tmp_path, FallbackModel(SilentModel(), KeywordModel()))
    reply = bot.respond("What is happening with ticket T600?")
    assert reply == "Ticket T600 (laptop will not start) is open with normal priority."
