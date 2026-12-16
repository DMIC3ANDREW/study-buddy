# LEVEL 5: A shared Study Room 👫🌍
# Everyone who opens the link sees the SAME chat, live.
# You see your friend's questions, the robot's answers, and the scores,
# all updating by themselves every 2 seconds.

import threading
import streamlit as st
from study_buddy import RULES, run_agent, show_scores

st.set_page_config(page_title="Study Room", page_icon="🤖")


# One shared room for everybody (it lives on the computer running the app)
@st.cache_resource
def get_room():
    return {
        "lock": threading.Lock(),
        "messages": [{"role": "system", "content": RULES +
                      "\n\nStudents share this chat from different places. "
                      "Every message starts with the name of the student who sent it."}],
        "chat": [],          # what we show on screen: (who, text)
        "thinking": None,    # whose message the robot is working on
    }

room = get_room()

st.title("🤖 Study Room")

# Side panel: your name + live scoreboard
with st.sidebar:
    me = st.text_input("Your name", key="me", placeholder="Type your name")
    st.caption("Everyone with the link sees the same chat 👀")

    @st.fragment(run_every=3)
    def scoreboard():
        st.subheader("⭐ Scores")
        st.write(show_scores())
    scoreboard()

    if st.button("Clear the room"):
        with room["lock"]:
            del room["messages"][1:]
            room["chat"].clear()
        st.rerun()


# The shared chat: redraws itself every 2 seconds so you see your friend's messages
@st.fragment(run_every=2)
def show_room():
    if not room["chat"]:
        st.info("The room is empty. Say hi, or try: quiz us on fractions")
    for who, text in list(room["chat"]):
        with st.chat_message(who):
            st.write(text)
    if room["thinking"]:
        st.caption(f"🤖 Study Buddy is thinking about {room['thinking']}'s message...")

show_room()


# Sending a message
if msg := st.chat_input("Type here..."):
    if not me.strip():
        st.warning("Type your name in the side panel first! 👈")
    else:
        line = f"{me.strip()}: {msg}"
        with st.spinner("Study Buddy is thinking..."):
            with room["lock"]:                       # one message at a time
                room["chat"].append(("user", line))
                room["messages"].append({"role": "user", "content": line})
                room["thinking"] = me.strip()
                try:
                    answer = run_agent(room["messages"])
                except Exception as e:
                    answer = f"Oops, I couldn't reach my brain: {e}"
                room["chat"].append(("assistant", answer))
                room["thinking"] = None
        st.rerun()