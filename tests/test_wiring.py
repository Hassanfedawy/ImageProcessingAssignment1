"""Offline wiring test: scripted fake LLM + hash embedder. Verifies routing, tool execution and memory,
NOT answer quality (that needs the real embedder and LLM)."""
import os, sys
os.environ.setdefault("EMBED_BACKEND", "hash")
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from agent import build_agent


class Scripted(BaseChatModel):
    script: list
    i: int = 0
    @property
    def _llm_type(self): return "scripted"
    def bind_tools(self, tools, **kw): return self
    def _generate(self, messages, stop=None, run_manager=None, **kw):
        msg = self.script[self.i]; self.i += 1
        return ChatResult(generations=[ChatGeneration(message=msg)])


def run(script, q, thread="t"):
    a = build_agent(Scripted(script=script))
    st = a.invoke({"messages": [HumanMessage(q)]}, {"configurable": {"thread_id": thread}})
    return st["messages"]


def test_no_tool():
    msgs = run([AIMessage("Hello!")], "hi")
    assert not any(isinstance(m, ToolMessage) for m in msgs)


def test_time_tool():
    msgs = run([AIMessage("", tool_calls=[{"name": "get_time", "args": {"timezone": "Africa/Cairo"}, "id": "1"}]),
                AIMessage("done")], "date?")
    tm = [m for m in msgs if isinstance(m, ToolMessage)][0]
    assert "20" in tm.content and "UTC+" in tm.content, tm.content


def test_docs_tool_and_loop():
    import ingest, tools
    if not os.path.exists(ingest.DB_DIR): return
    msgs = run([AIMessage("", tool_calls=[{"name": "search_discord_docs", "args": {"query": "Invalid shard close code"}, "id": "1"}]),
                AIMessage("4010")], "q")
    tm = [m for m in msgs if isinstance(m, ToolMessage)][0]
    assert "source=" in tm.content and "cosine_distance" in tm.content


if __name__ == "__main__":
    for t in (test_no_tool, test_time_tool, test_docs_tool_and_loop):
        t(); print("PASS", t.__name__)
