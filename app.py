"""Bonus: Streamlit chat UI.  streamlit run app.py"""
import uuid, streamlit as st
from langchain_core.messages import HumanMessage, AIMessage
from agent import build_agent

st.set_page_config(page_title="Discord Activities Guide")
st.title("Discord Activities & Tutorials guide")
if "agent" not in st.session_state:
    st.session_state.agent, st.session_state.tid, st.session_state.log = build_agent(), str(uuid.uuid4()), []
for role, text in st.session_state.log:
    st.chat_message(role).write(text)
if q := st.chat_input("Ask about Discord Activities, tutorials, gateway close codes..."):
    st.chat_message("user").write(q)
    cfg = {"configurable": {"thread_id": st.session_state.tid}}
    with st.spinner("Thinking..."):
        msgs = st.session_state.agent.invoke({"messages": [HumanMessage(q)]}, cfg)["messages"]
    used = [c["name"] for m in msgs[-6:] if isinstance(m, AIMessage) for c in m.tool_calls]
    ans = msgs[-1].text + (f"\n\n_tools used: {', '.join(used)}_" if used else "")
    st.chat_message("assistant").write(ans)
    st.session_state.log += [("user", q), ("assistant", ans)]