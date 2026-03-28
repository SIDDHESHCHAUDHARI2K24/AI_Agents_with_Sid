# Sales prospecting agent

A **sales research assistant** in a single module (`agent.py`): it researches a company via web search, returns a short brief, drafts a cold email as JSON (`subject`, `body`), and can send the email through **Resend** only after explicit human approval (Streamlit button or CLI prompt).

This folder may grow into multiple modules later; today everything lives in one file for clarity while learning.

## Tools and stack

| Piece | Role |
|--------|------|
| **Anthropic Claude** (`claude-sonnet-4-20250514`) | Tool-use loop for research; second call for email copy (JSON only). |
| **Tavily** | Live web search backing the `research_company` tool. |
| **Resend** | Transactional email API when the user approves send. |
| **Streamlit** | Web UI: company, goal, run agent, review draft, approve send. |
| **python-dotenv** | Loads API keys from the repo-root `.env`. |

Python dependencies are declared in the root [`pyproject.toml`](../pyproject.toml).

## How it works

1. **Startup** — `load_dotenv()` runs at import; `Anthropic` and `TavilyClient` clients are created from environment variables.
2. **Research loop** — `run_agent(company, goal)` builds a system prompt with your sales goal, then loops up to `MAX_STEPS` (5), calling the Messages API with one registered tool: `research_company`.
3. **Guards** — Only tools in `MAX_TOOL_CALLS` are allowed; `call_tracker` enforces a per-tool ceiling (e.g. 3 searches). Disallowed tools or excess calls return an error string instead of running.
4. **Tool execution** — When Claude returns `tool_use`, `research_company` runs a Tavily query, aggregates top snippets, and the result is sent back as a `tool_result` message.
5. **Email draft** — `draft_email` calls Claude again with sanitized research (`sanitize` masks emails and `sk-…`-style patterns, truncates length).
6. **Send** — `send_resend_message` uses `RESEND_API_KEY`. The Streamlit path uses **Approve and Send**; the CLI path `send_with_approval` asks `[y/n]` before sending.

## Code structure (`agent.py`)

| Symbol | Responsibility |
|--------|----------------|
| `research_company` | Tavily search for company overview / news; returns text for the model. |
| `tools` | JSON schema passed to Claude for the single allowed tool. |
| `run_agent` | Multi-step Messages loop with tool_use / tool_result handling. |
| `MAX_TOOL_CALLS`, `call_tracker` | Allowlist and rate limits for tool calls. |
| `sanitize` | Redact sensitive patterns from research before email prompting. |
| `draft_email` | Second Claude call; expects JSON with `subject` and `body`. |
| `send_resend_message` | Sets Resend API key and sends email (from/to configured in code). |
| `send_with_approval` | CLI flow: research → draft → `input()` gate → optional send. |
| `streamlit_ui` | Streamlit app entry: session state, buttons, spinners, approval. |
| `client`, `tavily` | Module-level SDK clients. |

## Architecture diagram

```mermaid
flowchart TB
  subgraph entry [Entry points]
    streamlitUI[streamlit_ui]
    sendApproval[send_with_approval]
  end
  subgraph core [Agent core]
    runAgent[run_agent]
    claudeAPI[Claude Messages API]
    researchFn[research_company]
    draftFn[draft_email]
    sendFn[send_resend_message]
  end
  subgraph external [External services]
    tavilySvc[Tavily Search]
    resendSvc[Resend]
  end
  streamlitUI --> runAgent
  sendApproval --> runAgent
  runAgent --> claudeAPI
  claudeAPI -->|"tool_use research_company"| researchFn
  researchFn --> tavilySvc
  tavilySvc -->|"snippets"| researchFn
  researchFn -->|tool_result| claudeAPI
  claudeAPI -->|end_turn brief| runAgent
  streamlitUI --> draftFn
  sendApproval --> draftFn
  draftFn --> claudeAPI
  streamlitUI -->|"Approve and Send"| sendFn
  sendApproval -->|"y confirms"| sendFn
  sendFn --> resendSvc
```

## Run and configuration

1. From the **repository root**, copy `.env.example` to `.env` and set (names only, no secrets in git):

   - `ANTHROPIC_API_KEY`
   - `TAVILY_API_KEY`
   - `RESEND_API_KEY`

2. Install dependencies (see root README; e.g. `uv sync`).

3. Start the UI:

   ```bash
   streamlit run sales_agent/agent.py
   ```

**Resend:** The `from` and `to` addresses in `send_resend_message` must match your Resend account (verified domain, testing addresses, etc.). Adjust those values in `agent.py` to match your setup. See the root [README.md](../README.md#resend-email-configuration) for more detail.

## Security

- Do not commit API keys into this folder or into `agent.py`; use the root `.env` (ignored by git).
- If keys leak, rotate them in Anthropic, Tavily, and Resend dashboards immediately.
