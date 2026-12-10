import os
from typing import Annotated, TypedDict
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.memory import MemorySaver
from tools import TOOLS

SYSTEM = """You are a Discord developer-docs assistant for Discord Activities and the official developer tutorials.
Tools:
- search_discord_docs(query): the ONLY source for Discord facts. Call it for any Discord technical question. Write
  self-contained queries (replace 'that tutorial' with its actual name from the conversation).
- get_time(timezone): the ONLY source for the current date/time. Never guess the date. Default to UTC unless the user
  names a place or timezone.
Rules:
- Greetings and questions about what you can do: answer directly with NO tool call.
- If a request needs both docs and the date, call both tools.
- Put the page/tutorial title and the specific identifiers you need into each search query.
- When asked for a COMPLETE list (all variables, steps, codes), keep searching with differently worded queries until you
  have found the docs' own example or table for it. If you still cannot find the full list after a few searches, say what
  may be missing instead of presenting a partial list as complete.
- Use only the page or tutorial the user is asking about; do not mix in values from other guides.
- Answer ONLY from retrieved context. If the context does not contain the answer, say so plainly; do not invent
  endpoints, codes or env variables. Cite the source file(s) you used.
- Be concise; put code/config in fenced blocks."""


class State(TypedDict):
    messages: Annotated[list, add_messages]


def get_llm():
    # Gemini free tier: key from https://aistudio.google.com/apikey -> export GOOGLE_API_KEY=...
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(model=os.environ.get("LLM_MODEL", "gemini-2.5-flash"),
                                  temperature=0, max_retries=6)   # retries absorb free-tier rate limits


def build_agent(llm=None):
    llm = (llm or get_llm()).bind_tools(TOOLS)

    def call_model(state: State):
        return {"messages": [llm.invoke([SystemMessage(SYSTEM)] + state["messages"])]}

    g = StateGraph(State)
    g.add_node("agent", call_model)
    g.add_node("tools", ToolNode(TOOLS))
    g.add_edge(START, "agent")
    g.add_conditional_edges("agent", tools_condition)   # -> "tools" if tool_calls else END
    g.add_edge("tools", "agent")
    return g.compile(checkpointer=MemorySaver())          # MemorySaver = multi-turn memory per thread_id


def _draw_fallback(path):
    """Local picture of the graph (used when mermaid.ink is unreachable)."""
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    fig, ax = plt.subplots(figsize=(8, 3.6)); ax.axis("off"); ax.set_xlim(0, 12); ax.set_ylim(2.3, 6.0)
    nodes = {"START": (5.5, 5.3), "agent\n(LLM + bound tools)": (5.5, 3.4),
             "tools\nsearch_discord_docs,\nget_time": (9.9, 3.4), "END": (1.6, 3.4)}
    for label, (x, y) in nodes.items():
        ax.add_patch(FancyBboxPatch((x - 1.3, y - 0.5), 2.6, 1.0, boxstyle="round,pad=0.05", fc="#f2f0ff", ec="#5b4fcf"))
        ax.text(x, y, label, ha="center", va="center", fontsize=8)
    arrow = dict(arrowstyle="->", color="#333")
    ax.annotate("", xy=(5.5, 3.95), xytext=(5.5, 4.8), arrowprops=arrow)
    ax.annotate("", xy=(8.55, 3.65), xytext=(6.85, 3.65), arrowprops=arrow); ax.text(7.7, 3.85, "tool_calls", ha="center", fontsize=8)
    ax.annotate("", xy=(6.85, 3.15), xytext=(8.55, 3.15), arrowprops=arrow); ax.text(7.7, 2.8, "tool results", ha="center", fontsize=8)
    ax.annotate("", xy=(2.95, 3.4), xytext=(4.15, 3.4), arrowprops=arrow); ax.text(3.55, 3.6, "no tools", ha="center", fontsize=8)
    fig.savefig(path, dpi=160, bbox_inches="tight"); plt.close(fig)


def save_graph_picture(agent, stem="graph"):
    g = agent.get_graph()
    open(f"{stem}.mmd", "w").write(g.draw_mermaid())
    try:
        open(f"{stem}.png", "wb").write(g.draw_mermaid_png())   # official LangGraph render (needs mermaid.ink)
        return f"{stem}.png (mermaid)"
    except Exception:
        try:
            _draw_fallback(f"{stem}.png"); return f"{stem}.png (local fallback drawing) + {stem}.mmd"
        except Exception as e:
            return f"{stem}.mmd only ({type(e).__name__})"


if __name__ == "__main__":
    print(save_graph_picture(build_agent()))