# Learning AI

My step-by-step journey from a first LLM API call to AI agents and MCP servers. Each folder is one small Python project, and each builds on the ideas before it.

**Live demos**

- [Paviq](https://paviq.nishant-officialpost.workers.dev): add a chatbot to any website that answers only from your documents
- [nishantawasthi.in](https://nishantawasthi.in): chat with my resume
- [research.nishantawasthi.in](https://research.nishantawasthi.in): Deep Research MCP, which gives any AI app research tools

## Main project: Paviq

Paviq is a RAG chatbot platform I built while learning everything in this repo. It has its own repo: [nishant-awasthi026/Paviq](https://github.com/nishant-awasthi026/Paviq).

1. **Upload** your documents: PDF, Word, Excel, PowerPoint, Markdown or text.
2. **Configure** the bot from the dashboard: name, tone, system prompt, models, chunking and retrieval.
3. **Test** it in the Playground, which shows the passages behind each answer.
4. **Embed** it on your website with one script tag. The widget only runs on the websites you allow.
5. **Improve** it with Metrics, which shows the questions your documents couldn't answer.

Built with FastAPI, Qdrant, Sentence Transformers, Groq, MongoDB and React.

## Learning path

| # | Folder | What it covers | Built with |
|---|---|---|---|
| 1 | [LLM API CALL](LLM%20API%20CALL) | First API call: system message, temperature, token usage, finish reason | Groq |
| 2 | [STREAM LLM API](STREAM%20LLM%20API) | Printing the answer live as it is generated | Groq |
| 3 | [PYDANTIC_JSON](PYDANTIC_JSON) | Getting validated JSON from an LLM, plus 3 Pydantic lessons | Groq, Pydantic |
| 4 | [ReAct Chaining](ReAct%20Chaining) | An agent loop written by hand: Thought → Action → Observation | Groq |
| 5 | [PERSONAL CHAT](PERSONAL%20CHAT) | Resume chatbot: reads a PDF resume and answers questions like the candidate in an interview | FastAPI, Groq, Pydantic |
| 6 | [Embedding](Embedding) | Turning text into vectors and comparing meaning with cosine similarity | Sentence Transformers |
| 7 | [Vector DB](Vector%20DB) | Storing vectors in a database and searching them | Qdrant, Sentence Transformers |
| 8 | [AI AGENT](AI%20AGENT) | Research agent that picks its own tools: web, arXiv, Wikipedia, Crossref, GitHub, World Bank and time | LangGraph, Groq, Tavily |
| 9 | [MCP SERVER](MCP%20SERVER) | My first MCP server, and Deep Research MCP, which shares the agent's tools with any AI app | MCP Python SDK, Cloudflare Workers |

## Use Deep Research MCP

Nothing to clone. Add this URL to any AI app that supports remote MCP servers:

```
https://research.nishantawasthi.in/mcp
```

For Claude Code:

```bash
claude mcp add --transport http --scope user deep-research https://research.nishantawasthi.in/mcp
```

Steps for ChatGPT, Codex and Antigravity are on the [install page](https://research.nishantawasthi.in).

## Run it on your computer

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It also downloads the right Python version for each folder.

**1. Clone the repo**

```bash
git clone https://github.com/nishant-awasthi026/learning-ai.git
cd learning-ai
```

**2. Add your API keys**

Create a file named `.env` inside the folder you want to run, with the keys it needs:

| Folder | Keys in `.env` |
|---|---|
| LLM API CALL, STREAM LLM API, PYDANTIC_JSON, ReAct Chaining, PERSONAL CHAT | `GROQ_API_KEY` |
| AI AGENT | `GROQ_API_KEY`, `TAVILY_API` |
| Vector DB | `QDRANT_URL`, `QDRANT_API_KEY` |
| Embedding, MCP SERVER (`mymcpserver.py`) | none |

Get keys from [Groq](https://console.groq.com/keys), [Tavily](https://app.tavily.com) and [Qdrant Cloud](https://cloud.qdrant.io).

**3. Run it**

Go into the folder first, for example `cd "AI AGENT"`, then:

| Folder | Command |
|---|---|
| LLM API CALL | `uv run LLM_API_CALL.py` |
| STREAM LLM API, PYDANTIC_JSON, ReAct Chaining, AI AGENT | `uv run main.py` |
| PYDANTIC_JSON lessons | `uv run pydantic_lec1.py` (also `lec2`, `lec3`) |
| PERSONAL CHAT | `uv run uvicorn main:app --reload`, then open <http://localhost:8000> |
| Embedding | `uv run --with sentence-transformers main2.py` |
| Vector DB | `uv run --with sentence-transformers --with qdrant-client --with python-dotenv main.py` |
| MCP SERVER | `uv run mcp dev ./mymcpserver.py` (needs Node.js) |

Vector DB deletes and recreates a Qdrant collection named `Testing` on every run.
