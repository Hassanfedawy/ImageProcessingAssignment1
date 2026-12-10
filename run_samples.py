"""Runs the 5 required sample questions; writes outputs/samples.md (deliverables 5 and 7)."""
import uuid
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from agent import build_agent, save_graph_picture
from tools import retrieve

SAMPLES = [
    ("Docs only (CSP)", ["My embedded web app inside Discord gets blocked by the browser's Content Security Policy whenever it tries to fetch data from my external backend API. Why is this happening and how do I fix it?"]),
    ("Docs only (Invalid Shard)", ["What is the Gateway Close Event code for Invalid Shard, and can you reconnect?"]),
    ("Time only", ["What's today's date?"]),
    ("Both tools (2 turns, same thread)", ["What are Linked Roles in Discord?",
                                           "Give me the .env variables needed for that tutorial, with a comment header containing today's date."]),
    ("No tool", ["Hi, what can you help me with?"]),
]


def clip(s, n=700):
    return s if len(s) <= n else s[:n] + " ...[truncated]"


def main():
    agent = build_agent()
    out = ["# Sample questions: retrieved context and agent traces\n"]
    for name, turns in SAMPLES:
        out.append(f"\n## {name}\n")
        thread = {"configurable": {"thread_id": str(uuid.uuid4())}}
        for t_i, q in enumerate(turns, 1):
            out.append(f"### Turn {t_i}: {q}\n")
            before = len(agent.get_state(thread).values.get("messages", []))
            state = agent.invoke({"messages": [HumanMessage(q)]}, thread)
            new = state["messages"][before + 1:]
            results = {m.tool_call_id: m for m in new if isinstance(m, ToolMessage)}
            calls = [c for m in new if isinstance(m, AIMessage) for c in m.tool_calls]

            # Deliverable 5: the context the vector DB returned for each query the agent actually sent
            out.append("**Vector DB context (top 3 per search query, cosine distance):**\n")
            searches = [c for c in calls if c["name"] == "search_discord_docs"]
            if not searches:
                out.append("- (no retrieval performed for this question)")
            for c in searches:
                out.append(f"- query: `{c['args']['query']}`")
                for h in retrieve(c["args"]["query"], k=3):
                    out.append(f"  - `{h['source']}` / {h['heading'] or '(page intro)'} (d={h['distance']})\n    > "
                               + clip(h["text"].replace("\n", "\n    > "), 500))

            # Deliverable 7: tool calls, arguments, results, final answer (each result under its call)
            out.append("\n**Agent trace:**\n")
            if not calls:
                out.append("- (no tools called)")
            for c in calls:
                out.append(f"- tool call: `{c['name']}` args=`{c['args']}`")
                r = results.get(c["id"])
                if r is not None:
                    out.append(f"  - result: {clip(str(r.content), 400)!r}")
            out.append("\n**Final answer:**\n\n" + new[-1].text + "\n")
    open("outputs/samples.md", "w", encoding="utf-8").write("\n".join(out))
    print("wrote outputs/samples.md;", save_graph_picture(agent, "outputs/graph"))


if __name__ == "__main__":
    main()