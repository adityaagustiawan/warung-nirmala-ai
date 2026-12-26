# Warung Nirmala AI — Multilingual Agentic CLI & Town TUI

Built on the **AWS SBG AMIKOM Study Jam (Strands Agents)** project, adding:
- **1 custom Strands `@tool` (`recommend_member_combo`)** in `tools/my_tool.py` combining `data/members.json` + `data/menu.pdf` (zero extra Python packages)
- **Multilingual ReAct Warung AI Agent** with automatic language detection (**Bahasa Indonesia**, **Basa Jawa**, **English**), typo/slang/phonetic understanding, interactive order cart, member coupon calculation, and receipt checkout
- **Animated ASCII Town + Warung Nirmala Storefront TUI** (`warung_tui.py`) with live HUD, Evening/Morning themes (`/theme`), and town animation (`/town`)

## Global Install (`warung` CLI)

### Option 1 — npm (Windows CMD, PowerShell, macOS, Linux)

```bash
npm install -g github:adityaagustiawan/warung-nirmala-ai
warung
```

### Option 2 — Windows CMD (one-liner, no npm/git required)

```bat
curl -fsSL https://raw.githubusercontent.com/adityaagustiawan/warung-nirmala-ai/main/install.cmd -o "%TEMP%\warung-install.cmd" && "%TEMP%\warung-install.cmd"
```

Then open a new CMD window (or run right away) and type:

```bat
warung
```

### Option 3 — Windows PowerShell

```powershell
irm https://raw.githubusercontent.com/adityaagustiawan/warung-nirmala-ai/main/install.ps1 | iex
warung
```

### Option 4 — Linux / macOS / WSL (`curl | bash`)

```bash
curl -fsSL https://raw.githubusercontent.com/adityaagustiawan/warung-nirmala-ai/main/install.sh | bash
warung
```

### CLI Commands

```bash
warung                    # Launch animated Warung Nirmala Town TUI + interactive AI chat
warung --demo             # Run multi-turn multilingual demo (ID / JV / EN)
warung --live             # Start interactive chat using live Strands LLM (falls back to local ReAct if no API credit)
warung --check            # Run offline Strands + RAG verification
warung --no-anim          # Start chat without intro animation
```

Inside the TUI: `/town` (replay town animation), `/theme` (toggle `MALAM` / `PAGI`), `/menu`, `/members`, `/cart`, `/demo`, `/reset`, `/mode`, `/quit`.

---

## Original Study Jam Overview

Reference solution for the **AWS Study Jam (Agentic AI)** workshop: a
beginner-friendly **[Strands Agents](https://strandsagents.com)** (the open-source agent SDK from AWS) agent connected via
**LiteLLM** to any OpenAI-compatible model router or provider using
`LLM_API_KEY`, `LLM_BASE_URL`, and optional `LLM_MODEL`.

It exposes four tools:

| Tool | Input | What it does |
|---|---|---|
| `get_current_date` | none | today's date and weekday |
| `list_food` | none | lists all 16 dishes on the Warung Nirmala menu |
| `search_menu` | `query` | finds the 3 dishes closest to your words with a TF-IDF vector store built from `data/menu.pdf` |
| `recommend_member_combo` | `member_id`, `budget`, `try_new` | builds a personalized Warung meal combo within budget using a Nirmala Member's history, points, and best coupon |

## Project layout

```text
agent/
  agent.py                  Strands Agent and platform-agnostic LiteLLM config
  chat_model.py             LiteLLM model that also supports reasoning models
  rag.py                    PDF -> chunks -> TF-IDF vectors -> JSON -> cosine search
  __init__.py               lazy root_agent export
  .env.example              copy to agent/.env; set LLM_API_KEY and LLM_BASE_URL
tools/
  __init__.py               re-exports the tools
  get_current_date.py       tool: today's date
  list_food.py              tool: every dish on the menu
  search_menu.py            tool: search the menu
  my_tool.py                empty template for the mini challenge
  examples.py               example solutions for the mini challenge (member data)
data/
  menu.pdf                  dummy restaurant menu, RAG source of truth
  members.json              15 dummy members and their purchases in November, for the mini challenge
  members.xlsx              the same member data as a spreadsheet, to look at
  menu_index.json           vector store (gitignored, rebuilt automatically)
scripts/
  setup.ps1                 the Windows setup, started by setup.cmd
  setup_env.py              setup step: fill in agent/.env and try the agent
setup.cmd                   one-command setup for Windows
setup.sh                    one-command setup for macOS and Linux
MINI_CHALLENGE.md           practice answers and mini challenge walkthrough
run.py                      offline check, one live question, JSON output
requirements.txt            exact package versions tested for the study jam
```

## Configuration

`run.py` loads environment variables in order: existing shell environment ->
`agent/.env` -> root `.env` (empty `KEY=` lines are ignored so placeholders do
not mask real values).

| Variable | Required | Default | Description |
|---|---|---|---|
| `LLM_API_KEY` | yes | — | API key or virtual key for your router or provider |
| `LLM_BASE_URL` | yes | — | OpenAI-compatible base URL (usually ending in `/v1`) |
| `LLM_MODEL` | no | `openai/default` | Model ID; auto-prefixed with `openai/` if not already prefixed, or left unset so your router chooses the model |

## Run it

**Windows**

1. Got a ZIP? Right-click it, choose **Extract All**, change the location to `C:\studyjam`, then extract. The suggested location in Downloads is often too long for Windows.
2. Open the project folder, the one that contains `setup.cmd`.
3. Click the address bar of that window, type `cmd`, and press Enter.
4. In the black window, run:

```bat
.\setup.cmd
```

Do not double-click `setup.cmd`: Windows may block a double-clicked file that came from a ZIP, while the steps above work.

**macOS and Linux** (also WSL and Codespaces): open a terminal in the project folder and run:

```bash
bash setup.sh
```

No `unzip` on Linux? Extract the ZIP with `python3 -m zipfile -e aws-sbg-studyjam-strands-cheatsheet.zip .`

The setup installs everything the project needs, including Python, without touching the Python you already have. It then tests the project, asks for the server address and key from the organisers, and asks the agent one question.

**No server address or key yet?** Press Enter to skip; the setup still finishes and `run.py --check` works without them. Once you have them, add them in one of two ways:

- Run `.venv/bin/python scripts/setup_env.py` (Windows: `.venv\Scripts\python.exe scripts\setup_env.py`). It asks for both values and tests them, without installing anything again.
- Or open `agent/.env` in any text editor, fill in `LLM_BASE_URL=` and `LLM_API_KEY=`, and save.

The first run downloads roughly 100 MB and needs 1 GB of free disk space, so do it before the event if you can. **If anything fails, run the same command again.** It continues where it stopped and keeps your key.

<details>
<summary>Manual setup, if you prefer to type the commands yourself</summary>

Install [`uv`](https://docs.astral.sh/uv/), then run:

```bash
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements.txt
cp agent/.env.example agent/.env
```

</details>

Then try it. On Windows, replace `.venv/bin/python` with `.venv\Scripts\python.exe` in every command below (in Git Bash, `.venv/Scripts/python.exe`).

```bash
.venv/bin/python run.py --check                           # offline check (no API key needed)
.venv/bin/python run.py "what is today's date?"           # date tool
.venv/bin/python run.py "what food do you have?"          # list_food tool
.venv/bin/python run.py "I want something spicy"          # search_menu tool (RAG)
.venv/bin/python run.py --json "I want something spicy"   # JSON output
```

Expected live output:

```text
Question: I want something spicy
Tool call: search_menu({"query": "something spicy"})
Answer: Here's what we have for something spicy:
- Nasi Goreng Spesial — Rp 22.000 ...
```

The vector index is built automatically the first time it is needed and rebuilt
when `data/menu.pdf` changes.

## How the RAG works

1. **Source of truth.** `data/menu.pdf`, with 16 dishes in Makanan, Minuman and Camilan.
2. **Chunks.** `rag.extract_chunks()` uses `pypdf` to read the text and makes
   one chunk per dish: name, category, price, description.
3. **Vectors.** `rag.build_index()` tokenises each dish (lowercase, no
   stopwords, no numbers, name counted twice) and computes TF-IDF over the 16
   chunks. Each dish gets a sparse `{word: weight}` vector over a vocabulary
   of 114 words, L2-normalised.
4. **Vector store.** Chunks, vocabulary and vectors are saved as one JSON
   file, `data/menu_index.json`.
5. **Auto-build.** `rag.ensure_index()` builds the store when it is missing
   and rebuilds it when the PDF's SHA-256 differs from the stored one.
6. **Retrieval.** `rag.search(index, query, top_k=3)` builds the query vector
   with the same TF-IDF and scores each dish by the dot product over shared
   words. It returns up to 3 matches with `score > 0`.
7. **In the agent.** `search_menu` returns those matches to the model, and
   the model answers from them.

**Limitation:** TF-IDF matches words that appear in the menu text. A query
like "cheap" or a synonym like "hot" for "spicy" only matches if that word is
in a description. No embedding service is configured, which is why this demo
uses TF-IDF instead of semantic embeddings.

## How the tool-call loop works

1. `run.py` loads `LLM_API_KEY`, `LLM_BASE_URL`, and optional `LLM_MODEL` from
   the environment, `agent/.env`, or root `.env` (existing environment values
   win).
2. It imports `root_agent` from `agent/agent.py`. The agent is an `Agent`
   using `ChatModel` with `tools=[get_current_date, list_food, search_menu]`.
3. Your question goes to the model at `LLM_BASE_URL`.
4. The model reads each tool's name, type hints and docstring, picks one, and
   returns a tool-call request.
5. Strands runs your Python function and sends the result back to the model.
6. The model turns the result into the answer you see.

## Where to change things

| You want to… | Edit |
|---|---|
| change the router, key, or model | `agent/.env` (`LLM_BASE_URL`, `LLM_API_KEY`, optional `LLM_MODEL`) |
| change what the agent says | `INSTRUCTION` in `agent/agent.py` |
| change what a tool returns | the matching file in `tools/` |
| change retrieval (top_k, stopwords, weights) | `agent/rag.py` |
| add a tool | `tools/my_tool.py`, then switch it on in `agent/agent.py` |
| ask a different question | `.venv/bin/python run.py "what day is it?"` |

## Troubleshooting

| Message | Cause | Fix |
|---|---|---|
| `LLM_API_KEY is not set` | `agent/.env` missing or key empty | fill in `LLM_API_KEY` in `agent/.env`, or run `scripts/setup_env.py` |
| `LLM_BASE_URL is not set` | endpoint missing or empty | set `LLM_BASE_URL` in `agent/.env` to your router or provider base URL |
| `the endpoint rejected LLM_API_KEY` | key invalid or expired | check `LLM_API_KEY` in `agent/.env` |
| `Windows blocked a package file` | Smart App Control blocked a package | see [Smart App Control](#smart-app-control-windows-11) |
| `menu PDF missing` | `data/menu.pdf` deleted | copy it again from the original ZIP or repository |

## Smart App Control (Windows 11)

<details>
<summary>Only needed if you see "Windows blocked a package file"</summary>

Smart App Control blocks unsigned program files that Windows does not recognise. LiteLLM 1.92 and newer include such a file, so on some laptops the agent stops with:

```text
ImportError: DLL load failed while importing _rust: An Application Control policy has blocked this file.
```

**How this project avoids it.** It pins `litellm==1.91.5`, the last release written only in Python, so there is no LiteLLM file to block. That release needs Python 3.13 or older. Do not upgrade `litellm` or recreate `.venv` with Python 3.14.

**Already blocked?** Leave Smart App Control on and rebuild the environment:

1. Close every terminal and editor that uses this project.
2. Run `setup.cmd` again. It replaces a `.venv` made with another Python version, installs the pinned packages, and keeps `agent/.env`.

**Still blocked on another file?** Windows decides this online and the answer can change, so first try again later; the same file can be blocked now and allowed an hour from now. If you cannot wait, run the project on Linux instead, in [WSL](https://learn.microsoft.com/windows/wsl/install) or [GitHub Codespaces](https://github.com/features/codespaces), where Smart App Control does not apply (`bash setup.sh`).

Turning Smart App Control off is not needed. It lowers the protection of the whole laptop, and some Windows versions cannot turn it back on without a reset.

**Already turned it off?** The project works either way. To turn it back on, install the latest Windows updates, then open Windows Security > App & browser control > Smart App Control. If the switch is greyed out, that Windows version still needs a reset to enable it.

</details>
