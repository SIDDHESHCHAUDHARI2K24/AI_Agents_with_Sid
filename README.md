# AI agent experiments

This repository is a **personal sandbox** for **testing and building different AI agents**—to practice and learn on your own, through **courses**, **meetups**, workshops, or any other structured (or informal) study. It is **not** intended as a production service; it is a place to try ideas, follow tutorials, and keep small agent projects in one workspace.

Over time you can add more agent folders or experiments beside the ones here today.

## Agents in this repo

### Sales prospecting agent (`sales_agent/`)

The first example is a **Streamlit** app that uses **Claude** (tool use), **Tavily** for web research, and **Resend** for optional outbound email after you approve the draft.

- **Deep dive:** architecture, data flow, code map, and a Mermaid diagram → [`sales_agent/README.md`](sales_agent/README.md)

### Run the sales agent (quick start)

From the repository root:

```bash
streamlit run sales_agent/agent.py
```

Full setup (environment, dependencies) is below.

---

## Requirements

- Python **3.12+** (see `pyproject.toml`)

## Setup

1. Clone the repository.
2. Copy the environment template and add your API keys:

   ```bash
   cp .env.example .env
   ```

   Edit `.env` with real values for:

   - `ANTHROPIC_API_KEY` — [Anthropic Console](https://console.anthropic.com/)
   - `TAVILY_API_KEY` — [Tavily](https://tavily.com/)
   - `RESEND_API_KEY` — [Resend](https://resend.com/api-keys)

3. Install dependencies. With [uv](https://docs.astral.sh/uv/):

   ```bash
   uv sync
   ```

   Or with pip, install the packages listed under `[project] dependencies` in `pyproject.toml` (for example `pip install -e .` after ensuring build backend support, or install each package manually).

## Resend email configuration

Outgoing mail is sent through Resend in `send_resend_message` in `sales_agent/agent.py`. The **from** address and **to** recipient must match what Resend allows for your account (verified domain, onboarding addresses during testing, etc.). Update those fields in code to match your Resend setup before relying on send in production.

## Security

- **Do not commit** `.env`. Only `.env.example` (placeholders) belongs in git.
- If keys were ever committed, pasted publicly, or shared by mistake, **rotate them** in each provider’s dashboard immediately.
- Prefer **least privilege** on API keys (scoped tokens where offered).
- For production, prefer environment variables or a **secret manager** instead of keeping secrets only in a local file.

## Project layout

| Path | Purpose |
|------|---------|
| [`sales_agent/`](sales_agent/) | Sales prospecting agent; see [`sales_agent/README.md`](sales_agent/README.md). |
| `sales_agent/agent.py` | Agent loop, tools, email draft/send, Streamlit UI. |
| [`pyproject.toml`](pyproject.toml), [`uv.lock`](uv.lock) | Project metadata and locked dependencies (if using uv). |
| [`.env.example`](.env.example) | Template for required API key names (no secrets). |
| [`.python-version`](.python-version) | Preferred Python version for local tooling. |
| `main.py` | Placeholder script at the root (not required for the Streamlit app). |

More agent directories or notebooks may be added as you learn.

## License

Add a license if you distribute this project.
