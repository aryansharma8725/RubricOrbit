"""Keep conversations in the current Streamlit session."""
from copy import deepcopy
from datetime import datetime, timezone
from uuid import uuid4
import streamlit as st

def init():
    st.session_state.setdefault("chats", {})

def save(chat, turn):
    rows = st.session_state.chats.setdefault(chat, [])
    rows.append(dict(deepcopy(turn), row_id=uuid4().hex,
                     created=datetime.now(timezone.utc).isoformat(timespec="seconds")))

def read(chat):
    return deepcopy(st.session_state.chats.get(chat, []))

def history():
    return sorted([(cid, rows[0]["question"], len(rows), rows[-1]["created"])
                   for cid, rows in st.session_state.chats.items() if rows],
                  key=lambda row: row[-1], reverse=True)

def delete(chat):
    st.session_state.chats.pop(chat, None)

def update(chat, turn):
    rows = st.session_state.chats[chat]
    for index, old in enumerate(rows):
        if old["row_id"] == turn["row_id"]:
            rows[index] = deepcopy(turn)
            return
    raise KeyError("Turn missing from this session")
