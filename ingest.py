"""Clean -> chunk -> embed -> store the Discord Activities + Tutorials docs in Chroma."""
import os, re, sys, glob, json
from pathlib import Path

DOCS_ROOT = Path(os.environ.get("DOCS_ROOT", "discord-api-docs/developers"))
DB_DIR = os.environ.get("CHROMA_DIR", "chroma_db")
COLLECTION = "discord_docs"
EMBED_BACKEND = os.environ.get("EMBED_BACKEND", "bge")  # "bge" (real) | "hash" (offline smoke test only)
BGE_MODEL = "BAAI/bge-small-en-v1.5"
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
MAX_CHARS, OVERLAP_BLOCKS = 1400, 1

# Activities + Tutorials as required, plus ONE extra file: the gateway close-event table
# (needed for the "Invalid Shard" sample question; it is not in the two required folders).
EXTRA_FILES = ["topics/opcodes-and-status-codes.mdx"]


def source_files():
    files = sorted(glob.glob(str(DOCS_ROOT / "activities/**/*.mdx"), recursive=True))
    files += sorted(glob.glob(str(DOCS_ROOT / "tutorials/*.mdx")))
    files += [str(DOCS_ROOT / f) for f in EXTRA_FILES if (DOCS_ROOT / f).exists()]
    return files


# ---------------------------------------------------------------- cleaning
FENCE = re.compile(r"^(```|~~~)")

def _outside_code(text, fn):
    """Apply fn to prose only; fenced code blocks pass through untouched."""
    out, buf, in_code = [], [], False
    for line in text.split("\n"):
        if FENCE.match(line.strip()):
            if not in_code:
                out.append(fn("\n".join(buf))); buf = []
            in_code = not in_code
            out.append(line)
            continue
        (out if in_code else buf).append(line)
    if buf:
        out.append(fn("\n".join(buf)))
    return "\n".join(out)


def clean_mdx(raw):
    """Returns (title, description, cleaned_text, image_paths)."""
    title = desc = ""
    m = re.match(r"^---\n(.*?)\n---\n", raw, re.S)           # YAML frontmatter -> metadata only
    if m:
        fm, raw = m.group(1), raw[m.end():]
        t = re.search(r"^title:\s*(.+)$", fm, re.M); d = re.search(r"^description:\s*(.+)$", fm, re.M)
        title = t.group(1).strip().strip("\"'") if t else ""
        desc = d.group(1).strip().strip("\"'") if d else ""
    images = re.findall(r"!\[[^\]]*\]\((/images/[^)\s]+)\)", raw)
    images += re.findall(r"src=[\"'](/images/[^\"']+)[\"']", raw)

    def prose(t):
        t = re.sub(r"^\s*import\s.+$", "", t, flags=re.M)               # JSX import lines
        t = re.sub(r"<!--.*?-->|\{/\*.*?\*/\}", "", t, flags=re.S)       # comments
        t = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", t)                  # images -> alt text
        t = re.sub(r"<img[^>]*>", "", t)
        t = re.sub(r"<(Icon|ManualAnchor|LinkButton|YouTubeEmbed)\b[^>]*/>", "", t)  # self-closing widgets
        t = re.sub(r"<[A-Z][A-Za-z]*Icon\b[^>]*/?>", "", t)
        t = re.sub(r"</?(Card|CardGroup|Info|Warning|Tip|Note|Accordion|AccordionGroup|Steps|Step|Tabs|Tab|Frame)\b[^>]*>", "", t)  # keep inner text
        t = re.sub(r"</?(div|span|br|p|b|i|center)\b[^>]*>", "", t)
        t = re.sub(r"\[([^\]]+)\]\((?:/|\.|#|https?://)[^)]*\)", r"\1", t)   # links -> label only (relative URLs are dead outside the site)
        t = re.sub(r"[ \t]+$", "", t, flags=re.M)
        return t
    text = _outside_code(raw, prose)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return title, desc, text, sorted(set(images))


# ---------------------------------------------------------------- chunking
def _sections(text):
    """Split on #/##/###/#### headings (outside code fences), tracking the heading path."""
    sections, path, cur, in_code = [], [], [], False
    def flush():
        body = "\n".join(cur).strip()
        if body:
            sections.append((" > ".join(path), body))
    for line in text.split("\n"):
        if FENCE.match(line.strip()):
            in_code = not in_code
        h = None if in_code else re.match(r"^(#{1,4})\s+(.*?)\s*$", line)
        if h:
            flush(); cur.clear()
            lvl = len(h.group(1)); path[:] = path[:lvl - 1] + [h.group(2)]
        else:
            cur.append(line)
    flush()
    return sections


def _blocks(body):
    """Atomic blocks: fenced code, tables and paragraphs are never cut mid-way unless oversized."""
    blocks, cur, in_code = [], [], False
    for line in body.split("\n"):
        if FENCE.match(line.strip()):
            in_code = not in_code
        cur.append(line)
        if not in_code and line.strip() == "":
            blocks.append("\n".join(cur).strip()); cur = []
    if cur: blocks.append("\n".join(cur).strip())
    return [b for b in blocks if b]


def _split_big(block):
    if len(block) <= MAX_CHARS: return [block]
    lines, parts, cur = block.split("\n"), [], ""
    header = lines[:2] if lines[0].lstrip().startswith("|") else []   # repeat table header on each piece
    for ln in lines:
        if len(cur) + len(ln) + 1 > MAX_CHARS and cur:
            parts.append(cur); cur = "\n".join(header) + "\n" if header and ln not in header else ""
        cur += ln + "\n"
    if cur.strip(): parts.append(cur)
    return [p.strip() for p in parts]


def chunk_doc(title, text):
    chunks = []
    for heading, body in _sections(text):
        blocks = [p for b in _blocks(body) for p in _split_big(b)]
        group, size = [], 0
        for b in blocks:
            if group and size + len(b) > MAX_CHARS:
                chunks.append((heading, "\n\n".join(group)))
                group = group[-OVERLAP_BLOCKS:] if len(group[-1]) < 400 else []   # small overlap for continuity
                size = sum(map(len, group))
            group.append(b); size += len(b)
        if group: chunks.append((heading, "\n\n".join(group)))
    # contextual header on every chunk: page title + heading path
    return [f"{title}" + (f" > {h}" if h else "") + "\n\n" + c for h, c in chunks], [h for h, _ in chunks]


# ---------------------------------------------------------------- embeddings
class HashEmbedder:
    """Offline smoke-test only (no model download). NOT used for the real submission."""
    dim = 512
    def _v(self, t):
        import hashlib, math
        v = [0.0] * self.dim
        for w in re.findall(r"[a-z0-9_]+", t.lower()):
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % self.dim] += 1
        n = math.sqrt(sum(x * x for x in v)) or 1
        return [x / n for x in v]
    def embed_docs(self, texts): return [self._v(t) for t in texts]
    def embed_query(self, q): return self._v(q)


class BGEEmbedder:
    def __init__(self):
        from sentence_transformers import SentenceTransformer
        self.m = SentenceTransformer(BGE_MODEL)
    def embed_docs(self, texts): return self.m.encode(texts, normalize_embeddings=True, batch_size=32).tolist()
    def embed_query(self, q): return self.m.encode(BGE_QUERY_PREFIX + q, normalize_embeddings=True).tolist()


def get_embedder():
    return HashEmbedder() if EMBED_BACKEND == "hash" else BGEEmbedder()


def get_collection(reset=False):
    import chromadb
    client = chromadb.PersistentClient(path=DB_DIR)
    if reset:
        try: client.delete_collection(COLLECTION)
        except Exception: pass
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})  # cosine distance


def main():
    files = source_files()
    if not files: sys.exit(f"No .mdx files under {DOCS_ROOT}. Clone discord/discord-api-docs first.")
    ids, docs, metas = [], [], []
    for f in files:
        rel = os.path.relpath(f, DOCS_ROOT)
        raw = Path(f).read_text(encoding="utf-8")
        title, desc, text, images = clean_mdx(raw)
        title = title or Path(f).stem.replace("-", " ").title()
        chunks, headings = chunk_doc(title, text)
        for i, (c, h) in enumerate(zip(chunks, headings)):
            ids.append(f"{rel}::{i}"); docs.append(c)
            metas.append({"source": rel, "title": title, "heading": h, "chunk": i})
    emb = get_embedder()
    col = get_collection(reset=True)
    vecs = emb.embed_docs(docs)
    for s in range(0, len(ids), 256):
        col.add(ids=ids[s:s+256], documents=docs[s:s+256], metadatas=metas[s:s+256], embeddings=vecs[s:s+256])
    lens = [len(d) for d in docs]
    print(f"files={len(files)} chunks={len(docs)} avg_chars={sum(lens)//len(lens)} max_chars={max(lens)} backend={EMBED_BACKEND}")


if __name__ == "__main__":
    main()
