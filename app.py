# LEVEL 4: Turn your agent into a website 🌐
# This reuses the tools, rules and loop from study_buddy.py,
# and gives them a chat box in the browser.

import streamlit as st
from study_buddy import RULES, run_agent, show_scores

st.set_page_config(page_title="Study Buddy", page_icon="🤖")
st.title("🤖 Study Buddy")

# Side panel: names + who is typing right now
with st.sidebar:
    kid1 = st.text_input("Student 1", "Student 1")
    kid2 = st.text_input("Student 2", "Student 2")
    me = st.radio("Who's typing?", [kid1, kid2])
    if st.button("Start over"):
        st.session_state.clear()
        st.rerun()

# The memory (same idea as Level 2), kept while the page is open
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "system", "content": RULES + f"\n\nThe two students are {kid1} and {kid2}."}
    ]
    st.session_state.chat = []

# Show the chat so far
for who, text in st.session_state.chat:
    with st.chat_message(who):
        st.write(text)

# When someone types a message
if msg := st.chat_input("Type here... e.g. quiz us on fractions"):
    line = f"{me}: {msg}"
    st.session_state.chat.append(("user", line))
    with st.chat_message("user"):
        st.write(line)

    st.session_state.messages.append({"role": "user", "content": line})
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                answer = run_agent(st.session_state.messages)   # the same agent loop!
            except Exception as e:
                answer = f"Oops, I couldn't reach my brain: {e}"
        st.write(answer)
    st.session_state.chat.append(("assistant", answer))

# Scoreboard at the bottom of the side panel
with st.sidebar:
    st.subheader("⭐ Scores")
    st.write(show_scores())