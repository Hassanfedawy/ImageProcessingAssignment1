# Discord Activities & Tutorials guide agent

A LangGraph agent with two tools over the official Discord developer docs:

- `search_discord_docs(query)`: RAG over `developers/activities/**/*.mdx` and `developers/tutorials/*.mdx`
- `get_time(timezone)`: current date and time for an IANA timezone

## Run it

```bash
git clone --depth 1 https://github.com/discord/discord-api-docs.git
pip install -r requirements.txt
export GOOGLE_API_KEY=...               # free key: https://aistudio.google.com/apikey  (Windows cmd: set GOOGLE_API_KEY=...)
# optional: export LLM_MODEL=gemini-2.5-flash (default)
python ingest.py                        # builds ./chroma_db
python run_samples.py                   # writes outputs/samples.md and outputs/graph.png
streamlit run app.py                    # bonus: chat UI
python tests/test_wiring.py             # offline routing test (fake LLM, no downloads)
```

Env vars: `DOCS_ROOT` (default `discord-api-docs/developers`), `CHROMA_DIR` (default `chroma_db`), `LLM_MODEL`.

## 1. Chunking method and why

Heading-aware, then size-capped.

1. Split each page at `#`..`####` headings (ignoring `#` lines inside code fences) and keep the heading path.
2. Inside a section, pack whole blocks (paragraphs, fenced code blocks, tables) up to about 1400 characters. A code block or table is never cut unless it alone exceeds the cap; oversized tables are split by rows with the header repeated.
3. One small block is carried over into the next chunk as overlap, so a step that spans a boundary keeps its context.
4. Every chunk starts with `Page title > Heading > Subheading`, so a chunk such as "Adding scopes" still says which tutorial it belongs to.

Why: these docs are step-by-step guides where each heading is one idea. Fixed-size splitting would cut code samples and tables (the close-code table) in half and lose the page context that disambiguates generic headings like "Configure your app".

## 2. Chunk cleaning

Applied to prose only; fenced code is left byte-for-byte intact (the code is what developers ask about).

| Removed or normalized | Why |
|---|---|
| YAML frontmatter | Not content. `title` is kept and prepended to every chunk; `description` is read but not embedded |
| JSX `import ...` lines (snippets, icons) | Pure build plumbing, zero meaning, and they pollute embeddings |
| Mintlify tags: `Card`, `CardGroup`, `Info`, `Warning`, `Accordion`, `Steps`/`Step`, `Tabs`, `Frame`, plus self-closing icons, `ManualAnchor`, `LinkButton`, `YouTubeEmbed` | Tag markup is noise; the text inside is kept |
| Relative and absolute link URLs: `[text](/developers/...)` becomes `text` | Relative URLs are dead outside the docs site and add tokens that match nothing |
| Image markdown becomes its alt text; HTML/JSX comments removed | Images are not embedded (text model); comments are not content |
| 3+ blank lines collapsed, trailing whitespace stripped | Stable chunk sizes |

## 3. Embedding model

`BAAI/bge-small-en-v1.5` (sentence-transformers): 384-dim, strong retrieval quality for its size, runs on CPU, normalized embeddings. Queries use BGE's retrieval instruction prefix; documents do not.

## 4. Vector DB

Chroma (persistent), collection created with `hnsw:space = cosine`. Retrieval returns cosine *distance* (lower is closer).

## 5. Sample questions and the context the vector DB returned

Collection: Chroma, cosine distance (lower = closer). For each question the table lists the top-3 chunks returned for every query the agent sent. Full chunk text is in [`outputs/samples.md`](outputs/samples.md); regenerate with `python run_samples.py`.

### Docs only (CSP)

**Question:** My embedded web app inside Discord gets blocked by the browser's Content Security Policy whenever it tries to fetch data from my external backend API. Why is this happening and how do I fix it?

Query sent by the agent: `Content Security Policy CSP fetch external backend API Discord Activity Embedded App SDK`

| # | Source | Section | Cosine distance |
|---|---|---|---|
| 1 | `activities/building-an-activity.mdx` | Introduction > Step 5: Authorizing & authenticating users > Calling external resources fro... | 0.1884 |
| 2 | `activities/development-guides/networking.mdx` | Activity Proxy Considerations > Using External Resources | 0.2175 |
| 3 | `activities/overview.mdx` | Developing Activities > Embedded App SDK | 0.2259 |

Query sent by the agent: `URL Mappings Discord Developer Portal Networking Activity Proxy Considerations`

| # | Source | Section | Cosine distance |
|---|---|---|---|
| 1 | `activities/development-guides/networking.mdx` | Activity Proxy Considerations > Using External Resources | 0.1333 |
| 2 | `activities/development-guides.mdx` | Local Development > Networking | 0.1452 |
| 3 | `activities/development-guides/local-development.mdx` | Run Your Application Locally > Running Your Application Through A Network Tunnel > URL Map... | 0.165 |

### Docs only (Invalid Shard)

**Question:** What is the Gateway Close Event code for Invalid Shard, and can you reconnect?

Query sent by the agent: `Gateway Close Event Invalid Shard reconnect`

| # | Source | Section | Cosine distance |
|---|---|---|---|
| 1 | `topics/opcodes-and-status-codes.mdx` | Gateway | 0.2576 |
| 2 | `topics/opcodes-and-status-codes.mdx` | Gateway | 0.2607 |
| 3 | `topics/opcodes-and-status-codes.mdx` | Gateway | 0.276 |

### Time only

**Question:** What's today's date?

_No retrieval was performed (the question needs no docs)._

### Both tools (2 turns, same thread)

**Question:** What are Linked Roles in Discord?

Query sent by the agent: `Linked Roles`

| # | Source | Section | Cosine distance |
|---|---|---|---|
| 1 | `tutorials/configuring-app-metadata-for-linked-roles.mdx` | (page intro) | 0.1645 |
| 2 | `tutorials/configuring-app-metadata-for-linked-roles.mdx` | Creating an app > Trying it out > Creating the linked role | 0.2669 |
| 3 | `tutorials/configuring-app-metadata-for-linked-roles.mdx` | Creating an app > Trying it out > Acquiring the role | 0.2747 |

**Question:** Give me the .env variables needed for that tutorial, with a comment header containing today's date.

Query sent by the agent: `Configuring App Metadata for Linked Roles .env variables`

| # | Source | Section | Cosine distance |
|---|---|---|---|
| 1 | `tutorials/configuring-app-metadata-for-linked-roles.mdx` | Creating an app > Registering your metadata schema | 0.1602 |
| 2 | `tutorials/configuring-app-metadata-for-linked-roles.mdx` | (page intro) | 0.1758 |
| 3 | `tutorials/configuring-app-metadata-for-linked-roles.mdx` | Creating an app > Running your app > Remix the project > Project structure | 0.1959 |

Query sent by the agent: `Configuring App Metadata for Linked Roles DISCORD_CLIENT_ID DISCORD_CLIENT_SECRET`

| # | Source | Section | Cosine distance |
|---|---|---|---|
| 1 | `tutorials/configuring-app-metadata-for-linked-roles.mdx` | Creating an app > Registering your metadata schema | 0.1235 |
| 2 | `tutorials/configuring-app-metadata-for-linked-roles.mdx` | (page intro) | 0.1253 |
| 3 | `tutorials/configuring-app-metadata-for-linked-roles.mdx` | Creating an app > Running your app > Configure your app | 0.1564 |

### No tool

**Question:** Hi, what can you help me with?

_No retrieval was performed (the question needs no docs)._

## 6. The agent

`START -> agent -> (tool_calls? tools -> agent : END)`, with a `MemorySaver` checkpointer so Turn 2 of the two-tool example ("that tutorial") resolves from the same `thread_id`. The system prompt forbids guessing dates, requires answering only from retrieved context, and says greetings need no tool.

![graph](outputs/graph.png)

```mermaid
graph TD;
    __start__ --> agent;
    agent -.-> __end__;
    agent -.-> tools;
    tools --> agent;
```

## 7. Agent traces

For each question: the tools the agent called, their arguments, and the final answer (tool results abbreviated; full results in [`outputs/samples.md`](outputs/samples.md)).

### Docs only (CSP)

**Question:** My embedded web app inside Discord gets blocked by the browser's Content Security Policy whenever it tries to fetch data from my external backend API. Why is this happening and how do I fix it?

| Tool | Arguments | Result (abbreviated) |
|---|---|---|
| `search_discord_docs` | `{'query': 'Content Security Policy CSP fetch external backend API Discord Activity Embedded App SDK'}` | top hit `activities/building-an-activity.mdx` (d=0.1884) |
| `search_discord_docs` | `{'query': 'URL Mappings Discord Developer Portal Networking Activity Proxy Considerations'}` | top hit `activities/development-guides/networking.mdx` (d=0.1333) |

<details><summary>Final answer</summary>

**Why is this happening?**

Discord Activities run inside an iframe that is sandboxed via the **Discord proxy** (routed through Cloudflare Workers) to hide user/app IP addresses and block requests to unverified or malicious endpoints. 

When your web app attempts to fetch data directly from an external backend API URL, the browser's Content Security Policy (CSP) blocks the request because direct external requests aren't permitted unless routed through your configured proxy paths.

---

**How do I fix it?**

To allow network requests to external resources from inside your Activity, you need to configure **URL Mappings** in the Discord Developer Portal and, if needed, use the Embedded App SDK's `patchUrlMappings` utility.

**Step 1: Configure URL Mappings in the Developer Portal**
1. Go to the **Discord Developer Portal** and open your application's settings.
2. Navigate to the **URL Mappings** page under the **Activities** sidebar section.
3. Add a mapping specifying a prefix and your backend target. For example:
   * **PREFIX:** `/api`
   * **TARGET:** `your-backend-api.com`

Now, instead of fetching `https://your-backend-api.com/data`, you can make relative requests to `/api/data` through the Discord proxy.

**Step 2: (Optional) Handle Third-Party Libraries with `patchUrlMappings`**
If you are using a third-party library or an NPM module that hardcodes external URLs and cannot use relative paths easily, you can use the `patchUrlMappings` function from `@discord/embedded-app-sdk` to automatically rewrite network requests (`fetch`, `WebSocket`, and `XMLHttpRequest`) at runtime.

Example usage:

```javascript
import { patchUrlMappings } from '@discord/embedded-app-sdk';

const isProd = process.env.NODE_ENV === 'production';

async function setupApp() {
  if (isProd) {
    patchUrlMappings([{ prefix: '/api', target: 'your-backend-api.com' }]);
  }
  // Continue app initialization...
}
```
*(Note: `patchUrlMappings` modifies global fetch/XHR variables and should generally be used only when third-party libraries force direct external calls).*

Sources:
- `activities/development-guides/networking.mdx`
- `activities/building-an-activity.mdx`

</details>

### Docs only (Invalid Shard)

**Question:** What is the Gateway Close Event code for Invalid Shard, and can you reconnect?

| Tool | Arguments | Result (abbreviated) |
|---|---|---|
| `search_discord_docs` | `{'query': 'Gateway Close Event Invalid Shard reconnect'}` | top hit `topics/opcodes-and-status-codes.mdx` (d=0.2576) |

<details><summary>Final answer</summary>

The Gateway Close Event code for **Invalid shard** is **`4010`** (Description: *You sent us an invalid shard when identifying.*). 

You should **not** attempt to reconnect (`Reconnect: false`).

Source: `topics/opcodes-and-status-codes.mdx`

</details>

### Time only

**Question:** What's today's date?

| Tool | Arguments | Result (abbreviated) |
|---|---|---|
| `get_time` | `{'timezone': 'UTC'}` | Thursday, 2026-12-10 12:05:01 UTC (UTC+0000) |

<details><summary>Final answer</summary>

Today's date is Thursday, December 10, 2026 (UTC).

</details>

### Both tools (2 turns, same thread)

**Question:** What are Linked Roles in Discord?

| Tool | Arguments | Result (abbreviated) |
|---|---|---|
| `search_discord_docs` | `{'query': 'Linked Roles'}` | top hit `tutorials/configuring-app-metadata-for-linked-roles.mdx` (d=0.1645) |

<details><summary>Final answer</summary>

**Linked Roles** are a type of role in Discord that require users to connect to a third-party service and meet specific criteria set by an app or server admin. 

Key aspects of linked roles include:
* **Criteria:** Requirements can be as simple as connecting a third-party account, or more specific—such as having a verified account, reaching certain stats, or maintaining a minimum number of followers.
* **App Metadata:** Apps define their own role connection metadata schema (using endpoints like `PUT /users/@me/applications/<application_id>/role-connection`) which server admins can use to configure rules for roles in their servers.
* **OAuth2 Integration:** Apps must set up an OAuth2 flow requesting the `role_connections.write` scope to authenticate users and push updated role connection information to Discord.

Source: [Configuring App Metadata for Linked Roles](tutorials/configuring-app-metadata-for-linked-roles.mdx)

</details>

**Question:** Give me the .env variables needed for that tutorial, with a comment header containing today's date.

| Tool | Arguments | Result (abbreviated) |
|---|---|---|
| `get_time` | `{'timezone': 'UTC'}` | Thursday, 2026-12-10 12:05:05 UTC (UTC+0000) |
| `search_discord_docs` | `{'query': 'Configuring App Metadata for Linked Roles .env variables'}` | top hit `tutorials/configuring-app-metadata-for-linked-roles.mdx` (d=0.1602) |
| `search_discord_docs` | `{'query': 'Configuring App Metadata for Linked Roles DISCORD_CLIENT_ID DISCORD_CLIENT_SECRET'}` | top hit `tutorials/configuring-app-metadata-for-linked-roles.mdx` (d=0.1235) |

<details><summary>Final answer</summary>

```env
# Date: 2026-12-10

DISCORD_CLIENT_ID: <your OAuth2 client Id>
DISCORD_CLIENT_SECRET: <your OAuth2 client secret>
DISCORD_TOKEN: <your bot token>
DISCORD_REDIRECT_URI: https://<your-project-name>.glitch.me/discord-oauth-callback
COOKIE_SECRET: <random generated UUID>
```

Source: [Configuring App Metadata for Linked Roles](tutorials/configuring-app-metadata-for-linked-roles.mdx)

</details>

### No tool

**Question:** Hi, what can you help me with?

Tools called: **none**


<details><summary>Final answer</summary>

I can help you build and configure **Discord Activities**, write embedded apps using the **Embedded App SDK**, and work with official Discord developer tutorials. 

Specifically, I can assist with:
* Building and hosting Activities (including Cloudflare Workers setup)
* Using the Embedded App SDK (commands, states, auth, and networking)
* Content Security Policy (CSP), proxies, and gateway connections
* OAuth2 and linked roles for apps
* User-installable apps and community invites

Whenever you have a question or run into an issue while following a Discord guide or tutorial, just let me know!

</details>

## Scope notes

- **One extra file is indexed:** `topics/opcodes-and-status-codes.mdx`. The "Invalid Shard" close code (4010) is only documented there, not in the Activities or Tutorials folders, so the required sample question cannot be answered from those folders alone. Remove it from `EXTRA_FILES` in `ingest.py` to index only the two required folders; the agent should then say the answer is not in its docs.
- Bonus 2 (Streamlit app) is included as `app.py`. Bonus 1 (multimodal image embeddings) and bonus 3 (live status tool) are not implemented.