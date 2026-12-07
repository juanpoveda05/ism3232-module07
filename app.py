# app.py
# Author: Juan Poveda

import streamlit as st

from agent import SupportChatbot
from database import (
    all_tickets,
    approve_request,
    create_tables,
    reject_request,
    set_ticket_status,
    status_report,
    ticket_ids,
    waiting_requests,
)
from fallback_model import FallbackModel
from keyword_model import KeywordModel
from ollama_model import OllamaModel
from settings import DB_FILE, INSTRUCTIONS, MODEL_NAME
from tools import MarlowTools

COURSE_MODEL = "Course model, keyword rules if it is down"
KEYWORDS_ONLY = "Keyword rules only (no AI)"


def make_model(choice):
    """Return the model the sidebar asks for."""
    if choice == KEYWORDS_ONLY:
        return KeywordModel()
    return FallbackModel(OllamaModel(MODEL_NAME), KeywordModel())


def show(text):
    """Write text in the page. A $ is escaped so Streamlit does not read it as math."""
    st.markdown(text.replace("$", "\\$"))


create_tables(DB_FILE)
st.title("Marlow & Co. IT Help Desk")
choice = st.sidebar.radio("Model", [COURSE_MODEL, KEYWORDS_ONLY])
st.sidebar.caption(
    "If Ollama is not running, the keyword rules answer instead. "
    "They can look things up but cannot file a priority change."
)

if "bot" not in st.session_state:
    tools = MarlowTools(DB_FILE)
    st.session_state.bot = SupportChatbot(
        "Marlow IT", INSTRUCTIONS, tools, KeywordModel()
    )
bot = st.session_state.bot
bot.model = make_model(choice)

chat_tab, staff_tab = st.tabs(["Chat", "Staff"])

with chat_tab:
    for message in bot.history:
        if message["role"] != "tool":
            with st.chat_message(message["role"]):
                show(message["content"])
    user_message = st.chat_input(
        "Ask Marlow IT about a ticket, a device, or a priority change"
    )
    if user_message:
        with st.spinner("Marlow IT is thinking..."):
            bot.respond(user_message)
        st.rerun()

with staff_tab:
    if "notice" in st.session_state:
        st.success(st.session_state.notice)
        del st.session_state.notice

    st.subheader("Waiting for approval")
    waiting = waiting_requests(DB_FILE)
    if waiting == []:
        st.write("Nothing is waiting.")
    for request in waiting:
        number = request["number"]
        text_col, approve_col, reject_col = st.columns([4, 1, 1])
        text_col.text(
            f"Request {number}: {request['ticket_id']} to {request['new_value']}"
        )
        if approve_col.button("Approve", key=f"approve{number}"):
            st.session_state.notice = approve_request(DB_FILE, number)
            st.rerun()
        if reject_col.button("Reject", key=f"reject{number}"):
            st.session_state.notice = reject_request(DB_FILE, number)
            st.rerun()

    st.subheader("Tickets")
    st.dataframe(all_tickets(DB_FILE))

    st.subheader("Tickets by status")
    st.dataframe(status_report(DB_FILE))

    st.subheader("Change a ticket's status")
    with st.form("set_status"):
        ticket_id = st.selectbox("Ticket", ticket_ids(DB_FILE))
        status = st.selectbox("New status", ["open", "in progress", "closed"])
        if st.form_submit_button("Save"):
            set_ticket_status(DB_FILE, ticket_id, status)
            st.session_state.notice = f"Ticket {ticket_id} is now {status}."
            st.rerun()
