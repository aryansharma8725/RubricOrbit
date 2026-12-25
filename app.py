import os
from pathlib import Path
from uuid import uuid4

import streamlit as st

import database as db
from engine import MODES, compare, rank, retry


# PAGE CONFIGURATION

st.set_page_config(
    page_title="RubricOrbit",
    layout="wide"
)

s = st.session_state

# AI MODELS

models = {
    "GPT-OSS 20B": "openai/gpt-oss-20b",
    "Qwen 3.8 27B": "qwen/qwen3.8-27b",
    "GPT-OSS 120B": "openai/gpt-oss-120b"
}

# RESPONSE MODE

s.setdefault("mode", None)

# SESSION MANAGEMENT

s.setdefault("selected", list(models)[:2])
s.setdefault("night", False)

# Check whether the Groq API key exists

key = os.getenv("GROQ_API_KEY")

if not key:
    try:
        key = st.secrets.get("GROQ_API_KEY")
    except FileNotFoundError:
        pass


# SUPPORTING FUNCTIONS

def toggle_mode(name):
    s.mode = None if s.mode == name else name
    s.pop("sample", None)


def choose(name):
    if name in s.selected:
        s.selected.remove(name)
    else:
        s.selected.append(name)


# WEBSITE DESIGN - CSS

APP_DIR = Path(__file__).resolve().parent

def load_styles(filename):
    css = (APP_DIR / filename).read_text(encoding="utf-8")
    st.html(f"<style>{css}</style>")

load_styles("styles.css")
if s.night:
    load_styles("dark.css")


# BACKGROUND GRAPHICS

st.html("""
<div class="sky">

    <i></i>
    <i></i>

    <b style="
        top:29%;
        left:7%;
        width:34px;
        height:34px;">
    </b>

    <b style="
        top:18%;
        right:10%;
        width:20px;
        height:20px;">
    </b>

    <b style="
        top:69%;
        right:5%;
        width:48px;
        height:48px;">
    </b>

</div>
""")


# NAVIGATION BAR


db.init()
s.setdefault("chat", uuid4().hex)

def switch(chat=None):
    s.chat = chat or uuid4().hex
    s.prompt = ""
    s.mode = None
    s.pop("sample", None)
    s.pop("confirm", None)
    past = db.read(s.chat)
    if past:
        s.mode = past[-1].get("mode")
        s.selected = past[-1]["names"]

@st.dialog("Chat history")
def recent():
    rows = db.history()
    if not rows:
        st.write("Your first live comparison will appear here.")
    for cid, title, count, date in rows:
        st.caption(f"{date} · {count} message(s)")
        left, right = st.columns([4,1])
        if left.button(title[:65], key="open"+cid, width="stretch"):
            switch(cid)
            st.rerun()
        if right.button("Delete", key="del"+cid):
            s.confirm = cid
        if s.get("confirm") == cid:
            st.warning("Permanently delete this whole conversation?")
            if st.button("Yes, delete", key="yes"+cid):
                db.delete(cid)
                if cid == s.chat:
                    switch()
                s.pop("confirm", None)
                st.rerun()
            if st.button("Cancel", key="no"+cid):
                s.pop("confirm", None)
                st.rerun()

@st.dialog("About RubricOrbit")
def info():
    st.write("Each model sees up to eight previous questions and its own replies. The judge sees the same context. Its scores can be wrong.")
    st.write("History lasts only for this session. Refreshing may clear it.")

with st.container(
    horizontal=True,
    vertical_alignment="center",
    key="nav"
):

    with st.container():

        st.html("""
        <div class="logo">
            <i></i>Rubric<b>Orbit</b>
        </div>
        """)

    st.button("New Chat", on_click=switch)
    history = st.button(
        "History",
        icon=":material/history:"
    )

    about = st.button("About")

    st.button(
        "Light" if s.night else "Dark",
        on_click=lambda: s.update(
            night=not s.night
        )
    )

if history:
    recent()
elif about:
    info()

turns = db.read(s.chat)
if not turns:
    st.html("""
    <div class="hero">
    
        <h1>
            One prompt.
            <span>Multiple perspectives.</span>
        </h1>
    
        <p>
            Ask once and compare AI answers side by side.
        </p>
    
    </div>
    """)
with st.container(key="panel"):
    if not turns:
        st.html("""
        <div class="label">
            Your prompt
        </div>
        """)
    
        q = st.text_area(
            "Your prompt",
            key="prompt",
            height=150,
            label_visibility="collapsed",
            placeholder=MODES[s.mode][0] if s.mode else "What would you like to ask the models?",
        )
    
        # Response mode buttons
    
        with st.container(
            horizontal=True,
            key="chips",
            gap="small"
        ):
    
            for name in MODES:
    
                st.button(
                    name,
                    on_click=toggle_mode, args=(name,),
                    type="primary" if s.mode == name else "secondary",
                    key="mode_"+name,
                )
    
        # Model selection heading
    st.html(f"""
    <div class="label">
        Choose models
        <small>
            {len(s.selected)} selected
        </small>
    </div>
    """)

    # AI model selection

    with st.container(key="models"):

        for col, name in zip(
            st.columns(3),
            models
        ):

            active = name in s.selected

            col.button(
                name,

                type="primary"
                if active else "secondary",

                icon=":material/check_circle:"
                if active
                else ":material/add_circle_outline:",

                width="stretch",

                on_click=choose,

                args=(name,)
            )

    # Compare button

    if not turns:
        with st.container(key="run"):
    
            run = st.button(
                "Compare answers  →"
                if key
                else "Preview comparison  →",
    
                width="stretch"
            )
    
st.caption("Live · Groq receives your question and up to 8 prior turns. History lasts only for this session." if key else "Preview · Fixed sample only. Live comparisons are disabled.")
ready = len(s.selected) >= 2
if not ready:
    st.warning("Choose at least two models above.")


@st.dialog("Full answer", width="large")
def full(name, answer):
    st.subheader(name)
    with st.container(key="expandedAnswer"):
        st.markdown(answer)

def render(turn, latest, index=0):
    with st.chat_message("user"):
        if turn.get("mode"):
            st.caption(turn["mode"])
        st.text(turn["question"])
    names = turn["names"]
    grades = turn.get("scores", {})
    if not turn.get("demo"):
        rank(turn)
    winners = turn.get("winners", [])
    if winners:
        label = "Winner" if len(winners)==1 else "Tie"
        st.success(f"{label} · {', '.join(winners)} · {grades[winners[0]]['total_score']}/100")
    elif not turn.get("demo"):
        st.caption(f"{len(grades)} of {len(names)} scored · Ranking waits for all scores.")
        if any(n not in grades for n in turn["answers"]):
            if st.button("Retry missing scores", key=f"retry-{turn['row_id']}", disabled=not key):
                with st.spinner("Scoring saved answers…"):
                    retry(turn, turns[:index], key, progress=st.spinner)
                    db.update(s.chat, turn)
                st.rerun()
    for col, name in zip(st.columns(len(names)), names):
        with col:
            score = f" · {grades[name]['total_score']}/100" if name in grades else ""
            st.markdown(f"**{name}{score}**")
            if name in turn["answers"]:
                answer = turn["answers"][name]
                if st.button("Full answer", key=f"wide-{index}-{name}"):
                    full(name, answer)
                if name not in grades and not turn.get("demo"):
                    st.caption(turn.get("errors",{}).get(name,"Score pending · Retry above"))
                with st.container(border=True):
                    st.markdown(answer)
            else:
                st.warning(turn.get("failures", {}).get(name, "No reply saved."))
                if st.button(f"Retry {name}", key=f"answer-{turn['row_id']}-{name}", disabled=not key):
                    with st.spinner(f"Retrying {name}…"):
                        single = compare(turn["question"], turns[:index], [name], models, key, progress=st.spinner, mode=turn.get("mode"))
                        for field in ("answers", "scores", "errors", "failures"):
                            turn.setdefault(field, {}).pop(name, None)
                            turn[field].update(single.get(field, {}))
                        rank(turn)
                        db.update(s.chat, turn)
                    st.rerun()
    if turn.get("demo"):
        return
    with st.expander("AI Response Evaluation", expanded=latest):
        for col, name in zip(st.columns(len(names)), names):
            with col:
                st.markdown(f"### {name}")
                if name not in grades:
                    st.caption("Score unavailable")
                    continue
                g = grades[name]
                st.metric("Overall score", f"{g['total_score']}/100")
                st.progress(g["total_score"]/100)
                for field, limit in zip(("accuracy","relevance","clarity","completeness","instruction_following"),(35,20,15,15,15)):
                    st.write(f"{field.replace('_',' ').capitalize()}: {g[field]}/{limit}")
                for field, show in zip(("strengths","weaknesses","suggestion"),(st.success,st.error,st.info)):
                    show(f"{field.title()}: {g.get(field,'Unavailable')}")
        st.caption("AI judge estimates may contain errors.")
    if winners:
        total = grades[winners[0]]["total_score"]
        with st.container(key=f"verdict{index}"):
            st.markdown("**FINAL RESULT**")
            title = "Winner" if len(winners)==1 else "Draw"
            st.header(f"{title} · {' & '.join(winners)} · {total}/100", anchor=False)
            if turn.get("reason"):
                st.write(turn["reason"])
            ordered = turn["order"]
            st.write("   •   ".join(f"{n}  {grades[n]['total_score']}/100" for n in ordered))
        for name in winners:
            with st.expander(f"Read answer · {name}"):
                st.markdown(turn["answers"][name])
    else:
        st.info(f"Final result pending · {len(grades)} of {len(names)} scores available.")


if not turns and run and ready and not key:
        sample_answers = [

            "A spam filter learns from emails marked "
            "spam or safe. It uses these labels "
            "to classify new messages.",

            "Imagine sorting photos of fruit. "
            "After seeing examples labelled apple "
            "or pear, the model learns to label "
            "a new photo.",

            "A model learns from input and answer pairs. "
            "For example, past journeys and their actual "
            "durations help predict travel time."
        ]
        s.sample = dict(question="Explain supervised learning using an example from everyday life.", names=list(s.selected),
                        answers=dict(zip(s.selected,sample_answers)), demo=True)

if turns:
    with st.container(key="results"):
        for i, turn in enumerate(turns):
            if i:
                st.divider()
            render(turn, i == len(turns)-1, i)
    message = st.chat_input("Ask a follow-up…", key="chat_"+s.chat,
                            disabled=not (ready and key))
elif key:
    message = q if run and ready else None
else:
    message = None
    if s.get("sample"):
        with st.container(key="results"):
            render(s.sample, False)

if message is not None:
    if not message.strip():
        st.warning("Enter a question first.")
    else:
        with st.spinner("Comparing answers and scoring this turn…"):
            turn = compare(message.strip(), turns, s.selected, models, key, progress=st.spinner, mode=s.mode)
        if turn["answers"]:
            db.save(s.chat, turn)
            st.rerun()
        else:
            st.error("No models responded. Check Groq availability, your key and rate limits. Your chat is unchanged.")
            st.text(message)
