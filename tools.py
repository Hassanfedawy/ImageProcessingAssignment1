from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from langchain_core.tools import tool
import ingest

_emb = None
_col = None


def _retriever():
    global _emb, _col
    if _emb is None:
        _emb, _col = ingest.get_embedder(), ingest.get_collection()
    return _emb, _col


def retrieve(query: str, k: int = 5):
    """Raw retrieval (also used by run_samples.py to log the context the vector DB returns)."""
    emb, col = _retriever()
    res = col.query(query_embeddings=[emb.embed_query(query)], n_results=k,
                    include=["documents", "metadatas", "distances"])
    return [{"text": d, "source": m["source"], "heading": m["heading"], "distance": round(x, 4)}
            for d, m, x in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])]


@tool
def search_discord_docs(query: str) -> str:
    """Search the Discord developer docs (Activities guides, Tutorials, and the gateway close-event
    code table). Use for any question about building Discord Activities, the Embedded App SDK,
    activity networking/CSP/proxy, OAuth2 in activities, linked roles, user-installable apps,
    Cloudflare Workers hosting, community invites, or gateway close/opcode codes.
    Args: query - a self-contained search query (resolve pronouns like 'that tutorial' first)."""
    hits = retrieve(query, k=8)
    return "\n\n".join(f"[{i}] source={h['source']} | section={h['heading']} | cosine_distance={h['distance']}\n{h['text']}"
                       for i, h in enumerate(hits, 1))


@tool
def get_time(timezone: str = "UTC") -> str:
    """Get the current date and time in an IANA timezone (e.g. 'Africa/Cairo', 'UTC',
    'America/New_York'). Use whenever the user asks for today's date, the time, or wants the date
    written into something. Args: timezone - IANA timezone name."""
    try:
        now = datetime.now(ZoneInfo(timezone))
    except ZoneInfoNotFoundError:
        return f"Unknown timezone '{timezone}'. Use an IANA name such as 'UTC' or 'Africa/Cairo'."
    return now.strftime("%A, %Y-%m-%d %H:%M:%S %Z (UTC%z)")


TOOLS = [search_discord_docs, get_time]