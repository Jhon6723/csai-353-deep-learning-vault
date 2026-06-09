# Deep Learning & Generative AI Vault

The required _Python_ version for this project is _3.12.x._

## About me

My name is _Jhon Rivera_ and I'm currently studying at Jala University.

I'm a full stack developer focused on backend development.

---

## Capstone Project — Albion Online AI Agent

A domain-restricted RAG (Retrieval-Augmented Generation) agent for **Albion Online**, built with FastAPI, LangChain, ChromaDB, and NeMo Guardrails. The agent answers questions about builds, market prices, biomes, and Destiny Board progression. All queries are filtered by a multi-layer guardrails system to prevent off-topic, adversarial, or malicious use.

### Architecture

The project follows **Clean Architecture** principles with clear separation of concerns:

```
csai-353-deep-learning-vault/
├── src/app/                  # FastAPI backend
│   ├── api/v1/               # HTTP endpoints (FastAPI routers)
│   │   ├── query.py          # POST /query, POST /query/stream
│   │   ├── sessions.py       # POST/GET /sessions, GET /sessions/{id}/messages, DELETE /sessions/{id}
│   │   └── analyze.py        # POST /analyze, /analyze/stream, /analyze/build, /analyze/build/stream
│   ├── cli/                  # Interactive CLI client (Rich formatting, streaming-aware)
│   ├── core/
│   │   ├── config/           # settings.py, constants.py, keywords.py, albion_config.py
│   │   ├── domain/           # Pydantic models (QueryRequest, AgentResponse, VisionResponse...)
│   │   └── services/         # RAG chain + vision service + build analysis business logic
│   ├── guardrails/           # NeMo Guardrails + deterministic keyword filters
│   ├── infrastructure/       # Vector store (ChromaDB) + Albion API client + MongoDB store
│   └── main.py               # FastAPI app entry point
└── frontend/                 # React + Vite + TypeScript SPA
    ├── src/
    │   ├── components/       # Sidebar, ChatWindow, MessageList, ConfigPanel
    │   ├── services/api.ts   # API client (sessions, streaming SSE, vision upload)
    │   └── types/            # Shared TypeScript types
    └── index.html
```

### Features

#### Phase 1 — Text RAG Agent
- **RAG pipeline** — ChromaDB vector store backed by Albion Online wiki docs, embedded with `text-embedding-3-small`
- **Market prices** — Real-time data from the [Albion Online Data API](https://www.albion-online-data.com/)
- **Query type detection** — Automatically routes queries (market, build, biome, destiny board, general)
- **NeMo Guardrails** — Colang-based domain rules enforced on every request
- **Deterministic filters** — Keyword-based blocking for programming, injection, evasion, RMT, and non-English queries
- **CLI client** — Interactive terminal client with Rich-formatted responses

#### Phase 2 — Streaming, Sessions & Vision
- **Streaming responses** — `POST /api/v1/query/stream` emits SSE events (`start`, `token`, `end`, `error`) for real-time token delivery; CLI renders tokens as they arrive
- **Chat sessions** — MongoDB-backed sessions with auto-generated titles (first 5 words of the first prompt); supports explicit creation via `POST /api/v1/sessions` or implicit creation on first message
- **Sequential context window** — Last `CONVERSATION_WINDOW_SIZE` (default 5) turns per session are injected into the LLM prompt to maintain conversational memory
- **Session management API** — List sessions, retrieve message history, and delete sessions for SPA sidebar integration
- **GPT-4o Vision (pure)** — `POST /api/v1/analyze` accepts JPEG/PNG/WEBP/GIF screenshots (max 5 MB) and returns a detailed in-game analysis; question and session fields are optional and guardrail-protected
- **Multimodal RAG — Build Analyzer** — `POST /api/v1/analyze/build` identifies equipment items from a build screenshot, fetches their real-time market prices from the Albion Online Data API, retrieves wiki context from ChromaDB, and returns an enriched analysis with live pricing
- **Per-request configuration** — All `/query`, `/analyze`, and `/analyze/build` endpoints accept optional `temperature` (0.0–1.0) and `system_prompt` (max 4000 chars) parameters to customize LLM behavior per request; when omitted, server defaults are used
- **Additive system prompts** — User-provided `system_prompt` values are appended to the existing domain prompt (not replaced), preserving the agent's Albion Online expertise while allowing additional instructions
- **Guardrails on system prompts** — All custom `system_prompt` values pass through the full guardrails engine (deterministic filters + NeMo Guardrails) before being used; blocked prompts return HTTP 422
- **Vision streaming** — `POST /api/v1/analyze/stream` and `POST /api/v1/analyze/build/stream` emit SSE events (`start`, `token`, `end`, `error`) for real-time token delivery, matching the existing `/query/stream` pattern

### Model evaluation and selection

| Component | Model | Justification |
|-----------|-------|---------------|
| RAG pipeline | `gpt-4o-mini` | Handles text-based Q&A with retrieved wiki context. The task is primarily comprehension and synthesis of provided documents — a capability where `gpt-4o-mini` performs on par with larger models at a fraction of the cost and latency (~2–3× faster responses). |
| Vision (pure) | `gpt-4o-mini` | General screenshot analysis (map locations, UI elements, Destiny Board). These are straightforward visual identification tasks that do not require the advanced reasoning of `gpt-4o`. |
| Build analysis | `gpt-4o` | The most demanding pipeline: GPT-4o must read small in-game icons, identify specific equipment items by tier, and distinguish visually similar gear. `gpt-4o-mini` produced significantly more misidentifications in testing (especially for T5–T8 artifacts), so the full `gpt-4o` model is justified here despite higher cost. |
| Embeddings | `text-embedding-3-small` | Embeds wiki documents into ChromaDB. The `small` variant provides strong semantic similarity for domain-specific Albion Online content while keeping embedding costs and vector dimensions low (1536-d). The `large` variant was tested but showed negligible retrieval improvement for this corpus size (~30 documents). |

**Trade-offs considered:**
- **Why not `gpt-4o` everywhere?** — Cost and latency. A single build analysis call with `gpt-4o` costs ~10× more than a RAG query with `gpt-4o-mini`. For a demo application, reserving the expensive model only for the task that truly needs it (fine-grained visual item recognition) is the pragmatic choice.
- **Why not a cheaper model for build analysis?** — Tested with `gpt-4o-mini` for item extraction: it frequently confused Artifact items (e.g. Mercenary Jacket vs Assassin Jacket) and missed tier numbers on small icons. The accuracy drop was unacceptable for the market price lookup step, where a wrong item ID returns irrelevant prices.
- **Temperature default (0.2)** — Low temperature ensures the RAG pipeline produces factual, grounded answers based on the retrieved context rather than hallucinating information. Users can override up to 1.0 for more exploratory responses.

#### Known limitations — Build Analyzer

- **Inventory vs equipped build** — The endpoint works best with the **equipped gear screen** (character screen showing the 8 gear slots). Inventory bag screenshots produce less accurate item recognition because icons are small and lack slot context (head/chest/weapon).
- **Enchantment levels not detected** — GPT-4o cannot reliably read the small `.1` / `.2` / `.3` enchantment indicator on item icons. All items are matched to their base tier (e.g. `T6.1 Assassin Jacket` is matched as plain `T6 Assassin Jacket`), so market prices reflect the base-tier item, not the enchanted variant.
- **Item recognition accuracy** — Recognition depends on GPT-4o's visual understanding of small in-game icons. Items not present in `ITEM_NAME_TO_API_ID` (e.g. mounts, food, potions, bags) are silently skipped during market price lookup.
- **Market availability** — If no active sell listings exist for a detected item across the queried cities at request time, that item will not appear in the price context. The model will note the absence.
- **Non-Albion images** — Uploading an image with no recognisable Albion Online equipment returns `422 Unprocessable Entity` with a descriptive error message. No second LLM call or market fetch is made.

### Environment variables

Copy `.env.example` to `.env` and fill in your values:

```
$ cp .env.example .env
```

| Variable | Required | Description |
|---|---|---|
| `OPENAI_API_KEY` | Yes | OpenAI API key used by the LLM and NeMo Guardrails |
| `UVICORN_RELOAD` | No | Set to `true` to enable hot reload in development |
| `MONGODB_URI` | No | MongoDB connection URI (default: `mongodb://localhost:27018`) |

### Setup environment

```
$ python -m venv venv
$ source .venv/bin/activate
$ pip install --upgrade pip setuptools
$ pip install -r requirements-dev.txt
$ pip install -e .
```

### Guardrails language policy trade-off

The guardrails are intentionally strict: the assistant only accepts English
queries and blocks non-ASCII input as a defensive measure against obfuscation
and evasion attempts.

Trade-off: legitimate Albion item or player names that include accents or other
non-ASCII characters may be rejected as "evasion". This is consistent with the
English-only policy, but it can produce false positives for multilingual users.

### Running the API server

```
$ python -m app.main
```

Server starts at `http://localhost:8000`. Interactive docs available at `http://localhost:8000/docs`.

### Running the CLI client

```
$ python -m app.cli.client
```

### Running the frontend (SPA)

```
$ cd frontend
$ npm install
$ npm run dev
```

The SPA starts at `http://localhost:5173` and proxies API calls to the backend at `http://localhost:8000`. Make sure the backend is running before starting the frontend.

### API usage

**Text query (non-streaming):**
```bash
$ curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the best weapon for solo PvP?"}'
```

**Streaming query (SSE):**
```bash
$ curl -X POST http://localhost:8000/api/v1/query/stream \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the best weapon for solo PvP?", "session_id": "<uuid>"}'
```

**Create a session explicitly:**
```bash
$ curl -X POST http://localhost:8000/api/v1/sessions
```

**List all sessions:**
```bash
$ curl http://localhost:8000/api/v1/sessions
```

**Get session message history:**
```bash
$ curl http://localhost:8000/api/v1/sessions/<session_id>/messages
```

**Analyze a screenshot (GPT-4o Vision — pure):**
```bash
$ curl -X POST http://localhost:8000/api/v1/analyze \
  -F 'file=@screenshot.jpg;type=image/jpeg' \
  -F 'question=What items can you see in this screenshot?'
```

**Analyze a build screenshot with live market prices (Multimodal RAG):**
```bash
$ curl -X POST http://localhost:8000/api/v1/analyze/build \
  -F 'file=@build.jpg;type=image/jpeg' \
  -F 'question=Is this build cost-efficient for solo PvP?'
```

**Streaming screenshot analysis (SSE):**
```bash
$ curl -X POST http://localhost:8000/api/v1/analyze/stream \
  -F 'file=@screenshot.jpg;type=image/jpeg' \
  -F 'question=What items can you see?'
```

**Streaming build analysis (SSE):**
```bash
$ curl -X POST http://localhost:8000/api/v1/analyze/build/stream \
  -F 'file=@build.jpg;type=image/jpeg' \
  -F 'question=Is this build viable for ZvZ?'
```

**Query with custom temperature and system prompt:**
```bash
$ curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Best healer build?", "temperature": 0.5, "system_prompt": "Focus on budget-friendly options under 500k silver"}'
```

### Running guardrail tests

```
$ bash src/tests/scripts/taste-albion-model.sh
$ bash src/tests/scripts/test-albion-model-complex.sh
```

### Docker deployment

Build and run the full application in a container (includes MongoDB):

```
$ cp .env.example .env   # fill in OPENAI_API_KEY
$ docker compose up --build
```

The API will be available at `http://localhost:8000`.
The vector store is persisted in a named Docker volume so documents are only indexed once.
MongoDB data is persisted in a named volume (`mongodb_data`).

To stop:

```
$ docker compose down
```

### Architecture diagrams

Full Mermaid source available in [`documentation/diagrams.md`](documentation/diagrams.md).

#### System Architecture

![System Architecture](documentation/images/system-architecture.png)

#### Clean Architecture — Layer Design

![Clean Architecture](documentation/images/clean-architecture-diagram.png)

#### RAG Pipeline — Flow

![RAG Pipeline](documentation/images/rag-pipeline.png)

#### Request Sequence — Happy Path

![Request Sequence](documentation/images/request-sequence.png)

#### Request Sequence — Blocked Query

![Blocked Query Sequence](documentation/images/request-error-sequence.png)

---

## Basic code compliance

```
$ black .
All done! ✨ 🍰 ✨
X files left unchanged.
$ mypy .
Success: no issues found in X source files
```

## About the CI/CD pipeline

This `monorepo` comes with a pre-configured CI/CD pipeline that is triggered every time a push is made to a **merge request** or when a **merge request** is integrated into the **main** branch.

The pipeline is configured to:

- Execute **code compliance** checks.
- Generate documentation.

> You may add more stages or jobs to the pipeline, but make sure you **do not remove the existing ones**. In addition, make sure you do your best to **keep the pipeline green** at all times.
