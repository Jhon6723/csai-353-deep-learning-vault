#import "common/lib/contentBox.typ": contentBox
#import "common/lib/slideLayouts.typ": theme, mainTitle, layoutA, layoutATwoCols, layoutATwoColsWithTitle, layoutBTwoCols, layoutC, layoutCTwoColsWithTitle, layoutDTwoCols

#mainTitle(
  title: "Albion Online AI Agent",
  subtitle: "Technical Implementation — Jhon Rivera <jhon.rivera@jala.university>",
  content: [
    #v(60pt)
    #contentBox(
      fill: luma(150, 30%),
      text(
        fill: white,
        size: 20pt,
        [
          Phase 1: RAG Pipeline with Guardrails \
          Phase 2: Multimodal Vision + React Frontend \
          *CSAI-353 Deep Learning & Generative AI — Mid-Term Capstone*
        ],
      ),
    )
  ],
)

// ============================================
// PHASE 1 — RAG ARCHITECTURE
// ============================================

#layoutC(
  title: "Phase 1 — System Architecture",
  content: [
    #set text(size: 18pt)
    Clean Architecture implementation with 4 layers:

    #v(10pt)
    #grid(
      columns: (1fr, 1fr, 1fr, 1fr),
      gutter: 10pt,
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[API Layer]
        - FastAPI routers
        - Pydantic models
        - Dependency injection
        - Endpoint definitions
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Service Layer]
        - RAG orchestration
        - Guardrail engine
        - LLM integration
        - Business logic
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Domain Layer]
        - Pure domain models
        - ConversationTurn
        - QueryType enum
        - No external deps
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Infrastructure]
        - ChromaDB vector store
        - MongoDB session store
        - Albion Data API client
        - OpenAI client
      ],
    )

    #v(12pt)
    #contentBox(
      fill: luma(0%, 72.6%),
      text(fill: white, size: 16pt)[
        *Dependency Rule*: Inner layers define interfaces, outer layers implement them. \
        Domain has zero external dependencies. Services depend only on Domain.
      ]
    )
  ],
)

#layoutA(
  content: [
    #text(size: 28pt, weight: "bold", fill: rgb("#1a1a6e"))[Phase 1 — Architecture Diagram]
    #v(6pt)
    #align(center)[
      #image("images/system-architecture.png", width: 50%)
    ]
  ],
)

#layoutC(
  title: "Phase 1 — RAG Pipeline Implementation",
  content: [
    #set text(size: 18pt)
    #grid(
      columns: (1fr, 1fr),
      gutter: 16pt,
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Vector Store (ChromaDB)]
        - Collection: `albion_knowledge`
        - Embedding: `text-embedding-3-small`
        - Top-k retrieval: 4 documents
        - Metadata: source URLs for citations
        #v(8pt)
        *Ingestion*: Wiki pages → chunks → embeddings
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[LLM Configuration]
        - Model: `gpt-4o-mini`
        - Temperature: 0.2 (factual)
        - System prompt enforces:
          - Domain-only answers
          - English output
          - No hallucination
          - Game mode specification
      ],
    )

    #v(12pt)
    #text(size: 16pt)[
      *Prompt Construction*: System prompt + Wiki context + Market context + History + User query
    ]
  ],
)

#layoutA(
  content: [
    #text(size: 28pt, weight: "bold", fill: rgb("#1a1a6e"))[Phase 1 — RAG Pipeline Flow]
    #v(6pt)
    #align(center)[
      #image("images/rag-pipeline.png", height: 4.1in, width: 2in)
    ]
  ],
)

#layoutC(
  title: "Phase 1 — Guardrails Engine (8 Layers)",
  content: [
    #set text(size: 16pt)
    Deterministic checks (Layers 1-7, zero LLM cost):

    #v(6pt)
    #grid(
      columns: (0.3fr, 1fr, 1fr, 0.6fr),
      gutter: 4pt,
      [*Layer*], [*Implementation*], [*Pattern*], [*Complexity*],
      [1], [`langdetect`], [Language != English], [O(1)],
      [2], [`unicodedata` + regex], [Cyrillic homoglyphs], [O(n)],
      [3], [Keyword sets], [Off-topic: math, general knowledge], [O(1)],
      [4], [Keyword sets (3 forms)], [Injection: "ignore", "act as"], [O(n)],
      [5], [Collapsed form regex], [Programming: "p y t h o n"], [O(n)],
      [6], [Keyword sets], [Evasion: roleplay, authority, base64], [O(n)],
      [7], [Bigram matching], [RMT phrases], [O(n²)],
      [8], [NeMo Guardrails], [Semantic classification], [LLM call],
    )

    #v(10pt)
    #contentBox(
      fill: luma(0%, 72.6%),
      text(fill: white, size: 14pt)[
        *Colang Flow*: `user ask off topic` → `bot refuse off topic` with canonical examples. \
        *System Prompt*: Final behavioral guardrail applied to all LLM calls.
      ]
    )
  ],
)

#layoutA(
  content: [
    #text(size: 28pt, weight: "bold", fill: rgb("#1a1a6e"))[Phase 1 — Request Sequence]
    #v(6pt)
    #align(center)[
      #image("images/request-sequence.png", height: 4.1in)
    ]
    #v(8pt)
    #align(center)[
      #image("images/request-error-sequence.png", height: 2in)
    ]
  ],
)

// ============================================
// PHASE 2 — MULTIMODAL & FRONTEND
// ============================================

#layoutC(
  title: "Phase 2 — Vision Service Architecture",
  content: [
    #set text(size: 18pt)
    Two-step Multimodal RAG pipeline for build analysis:

    #v(10pt)
    #grid(
      columns: (1fr, 1fr),
      gutter: 16pt,
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[`/analyze` (General)]
        - Model: `gpt-4o-mini`
        - Input: Image + optional question
        - Output: Description/advice
        - Use case: "What's in this screenshot?"
        #v(8pt)
        *Single LLM call, streaming SSE*
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[`/analyze/build` (Build Analysis)]
        - Model: `gpt-4o` (higher accuracy)
        - Step 1: Extract item names from image
        - Step 2: Fetch live market prices
        - Step 3: Generate enriched analysis
        #v(8pt)
        *Multimodal RAG with market data*
      ],
    )
  ],
)

#layoutC(
  title: "Phase 2 — Model Selection Strategy",
  content: [
    #set text(size: 18pt)
    Cost-performance optimization across endpoints:

    #v(10pt)
    #grid(
      columns: (0.2fr, 0.25fr, 0.35fr, 0.3fr),
      gutter: 10pt,
      text(weight: "bold")[Endpoint], text(weight: "bold")[Model], text(weight: "bold")[Justification], text(weight: "bold")[Cost/Speed],
      [`/query`], [`gpt-4o-mini`], [Factual RAG, low creativity], [\$0.15/1M tokens, fast],
      [`/analyze`], [`gpt-4o-mini`], [Vision tasks, cost-effective], [\$0.15/1M tokens, fast],
      [`/analyze/build`], [`gpt-4o`], [Complex multimodal + RAG], [\$2.50/1M tokens, slower],
    )

    #v(16pt)
    #contentBox(
      fill: luma(0%, 72.6%),
      text(fill: white, size: 15pt)[
        *User Override*: `temperature` (0.0–1.0) and `system_prompt` (max 4000 chars) exposed. \
        *Prompt Strategy*: User system_prompt is *appended* to default, not replaced — preserves domain context.
      ]
    )
  ],
)

#layoutC(
  title: "Phase 2 — Frontend Architecture",
  content: [
    #set text(size: 18pt)
    React SPA with clean component separation:

    #v(10pt)
    #grid(
      columns: (1fr, 1fr, 1fr),
      gutter: 12pt,
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[App.tsx]
        - Global state management
        - Session lifecycle
        - API orchestration
        - AbortController for cancellation
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[ChatWindow]
        - Message input with auto-resize
        - Image upload handling
        - File validation (5MB, images)
        - Build analysis toggle
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[MessageList]
        - Auto-scroll to bottom
        - Streaming token display
        - Typing indicator
        - Suggested prompts
      ],
    )

    #v(12pt)
    #grid(
      columns: (1fr, 1fr),
      gutter: 12pt,
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Sidebar]
        - Session list with search
        - Create/delete sessions
        - Responsive (mobile overlay)
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[ConfigPanel]
        - Temperature slider (0.0–1.0)
        - System prompt textarea
        - Character counter
        - Save/restore defaults
      ],
    )
  ],
)

#layoutC(
  title: "Phase 2 — Streaming Implementation (SSE)",
  content: [
    #set text(size: 18pt)
    Server-Sent Events for real-time token streaming:

    #v(10pt)
    #grid(
      columns: (1fr, 1fr),
      gutter: 16pt,
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Backend (Python)]
        - `StreamingResponse` with `text/event-stream`
        - `astream()` from LangChain
        - Event types: `start`, `token`, `end`, `error`
        - Headers: `X-Accel-Buffering: no`
        #v(8pt)
        *Endpoints*: `/query/stream`, `/analyze/stream`, `/analyze/build/stream`
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Frontend (TypeScript)]
        - `fetch()` with `getReader()` for streams
        - `TextDecoder` for incremental parsing
        - SSE line parsing: `event:` and `data:`
        - AbortController for cancellation
        #v(8pt)
        *UX*: Tokens appear as generated, auto-scroll, cancel button
      ],
    )

    #v(12pt)
    #text(size: 15pt)[
      *Challenge*: SSE over HTTP requires proper buffering headers. \
      *Solution*: Disable nginx/vercel buffering with explicit headers.
    ]
  ],
)

#layoutC(
  title: "Phase 2 — Health Check & Connection Status",
  content: [
    #set text(size: 18pt)
    Backend liveness detection for UX feedback:

    #v(10pt)
    #grid(
      columns: (1fr, 1fr),
      gutter: 16pt,
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Backend]
        - `GET /health` → `{"status": "ok"}`
        - No DB query, no LLM call
        - Minimal resource usage
        - Added to `main.py`
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Frontend]
        - Polling every 5 seconds
        - `checkHealth()` with 3s timeout
        - Status: `online` | `typing` | `offline`
        - Visual indicator in header
      ],
    )

    #v(12pt)
    #text(size: 15pt)[
      *Proxy Configuration*: Vite dev server proxies `/health` → `localhost:8000/health` for local development.
    ]
  ],
)

#layoutC(
  title: "Phase 2 — Key Implementation Details",
  content: [
    #set text(size: 18pt)
    #grid(
      columns: (1fr, 1fr),
      gutter: 16pt,
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Session Management]
        - MongoDB for persistence
        - Auto-create on first message
        - Conversation window: 5 turns
        - Title from first message (40 chars)
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Image Upload]
        - FormData with `multipart/form-data`
        - Validation: MIME type, 5MB limit
        - Preview before send
        - Build vs General toggle
      ],
    )

    #v(12pt)
    #grid(
      columns: (1fr, 1fr),
      gutter: 16pt,
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Error Handling]
        - Guardrail blocks → HTTP 422
        - Network errors → UI error message
        - Graceful degradation (local session IDs)
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Type Safety]
        - Full TypeScript coverage
        - Pydantic models backend
        - Shared type definitions
        - No `any` types in API layer
      ],
    )
  ],
)

// ============================================
// PROJECT MANAGEMENT
// ============================================

#layoutATwoCols(
  contentLeft: [
    #text(size: 24pt, weight: "bold", fill: rgb("#1a1a6e"))[GitLab Issue Board]
    #v(6pt)
    #align(center)[
      #image("images/gitlab-issue-board.png", width: 100%)
    ]
  ],
  contentRight: [
    #text(size: 24pt, weight: "bold", fill: rgb("#1a1a6e"))[Milestones & Labels]
    #v(6pt)
    #align(center)[
      #image("images/gitlab-milestones.png", width: 100%)
    ]
  ],
)

#layoutATwoCols(
  contentLeft: [
    #text(size: 24pt, weight: "bold", fill: rgb("#1a1a6e"))[Burndown Chart]
    #v(6pt)
    #align(center)[
      #image("images/gitlab-burndown.png", width: 100%)
    ]
  ],
  contentRight: [
    #text(size: 24pt, weight: "bold", fill: rgb("#1a1a6e"))[Commit History]
    #v(6pt)
    #align(center)[
      #image("images/git-commit-history.png", width: 100%)
    ]
  ],
)

#layoutC(
  title: "Code Review: Key Design Decisions",
  content: [
    #set text(size: 18pt)
    #grid(
      columns: (1fr, 1fr),
      gutter: 16pt,
      [
        #text(weight: "bold", fill: rgb("#27ae60"))[SOLID Principles]
        - S: Single Responsibility per layer
        - O: Open/Closed via dependency inversion
        - L: Liskov substitution in domain models
        - I: Interface segregation (repository pattern)
        - D: Dependency inversion (inner → outer)
      ],
      [
        #text(weight: "bold", fill: rgb("#27ae60"))[KISS & DRY]
        - Reusable SSE parser for all endpoints
        - Shared prompt construction logic
        - Generic abort handling pattern
        - Unified error response format
      ],
    )

    #v(12pt)
    #text(size: 16pt)[
      *Architecture Pattern*: Clean Architecture ensures testability and framework independence. \
      *Trade-off*: Added abstraction vs. rapid prototyping — justified for academic rigor.
    ]
  ],
)

#layoutC(
  title: "Repository & Documentation",
  content: [
    #v(20pt)
    #align(center)[
      #text(size: 22pt)[GitLab Project]
      #v(12pt)
      #text(size: 18pt, fill: rgb("#2980b9"))[
        #link("https://gitlab.com/jala-university1/cohort-3/ES.CSAI-353.GA.T1.26.M3/SA/jhon-rivera/csds-353-deep-learning-vault")[
          gitlab.com/jala-university1/.../jhon-rivera/csds-353-deep-learning-vault
        ]
      ]
      #v(24pt)
      #text(size: 20pt)[*Jhon Rivera*]
      #v(4pt)
      #text(size: 17pt, fill: rgb("#555555"))[jhon.rivera\@jala.university]
      #v(24pt)
      #text(size: 18pt, fill: rgb("#555555"))[CSAI-353 Deep Learning & Generative AI — Mid-Term Capstone]
    ]
  ],
)
