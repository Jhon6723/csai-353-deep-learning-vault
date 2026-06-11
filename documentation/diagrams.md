# Albion Online AI Agent — Architecture Diagrams

## 1. System Architecture (C4 — Container Level)

```mermaid
graph TB
    User(["User\n(CLI or HTTP client)"])

    subgraph Container["Albion Online AI Agent · Docker Compose"]
        CLI["CLI Client\napp.cli.client\n(streaming-aware)"]

        subgraph API["FastAPI"]
            QR["POST /api/v1/query\nPOST /api/v1/query/stream"]
            SR["POST /api/v1/sessions\nGET /api/v1/sessions\nGET /sessions/{id}/messages\nDELETE /sessions/{id}"]
            VR["POST /api/v1/analyze\nPOST /api/v1/analyze/stream\n(gpt-4o-mini)"]
        BR["POST /api/v1/analyze/build\nPOST /api/v1/analyze/build/stream\n(gpt-4o)"]
        HR["GET /api/v1/health"]
        end

        GE["Guardrails Engine\napp.guardrails.engine"]
        RAG["RAG Service\napp.core.services.rag_service"]
        VIS["Vision Service\napp.core.services.vision_service"]
        BAS["Build Analysis Service\napp.core.services.build_analysis_service"]
        VS["Vector Store\nChromaDB · text-embedding-3-small"]
        LLM_MINI["LLM\nOpenAI gpt-4o-mini"]
        LLM_VISION["LLM\nOpenAI gpt-4o-mini\n(vision - general)"]
        LLM_BUILD["LLM\nOpenAI gpt-4o\n(vision + RAG - build)"]
        CS["Conversation Store\napp.infrastructure.conversation_store"]
    end

    AODA["Albion Online\nData API\n(external)"]
    MONGO[("MongoDB\nsessions +\nconversation_turns")]

    User -->|"question (HTTP POST)"| QR
    User -->|"screenshot (multipart)"| VR
    User -->|"session CRUD (HTTP)"| SR
    User -->|"interactive prompt"| CLI
    CLI -->|"HTTP POST / SSE"| QR
    QR -->|"query string"| GE
    GE -->|"GuardrailsResult"| QR
    QR -->|"QueryRequest"| RAG
    RAG -->|"get/save turns"| CS
    SR -->|"CRUD sessions"| CS
    CS <-->|"read/write"| MONGO
    RAG -->|"similarity search"| VS
    RAG -->|"fetch prices"| AODA
    RAG -->|"prompt + context + history"| LLM_MINI
    LLM_MINI -->|"answer / token stream"| RAG
    RAG -->|"AgentResponse / SSE tokens"| QR
    QR -->|"JSON / event-stream"| User
    VR -->|"question"| GE
    VR -->|"image + question"| VIS
    VIS -->|"get/save turns"| CS
    VIS -->|"multimodal message"| LLM_VISION
    LLM_VISION -->|"analysis text"| VIS
    VIS -->|"VisionResponse"| VR
    VR -->|"JSON / SSE"| User

    BR -->|"image + question"| BAS
    BAS -->|"Step 1: extract items"| LLM_BUILD
    LLM_BUILD -->|"item list"| BAS
    BAS -->|"Step 2: fetch prices"| AODA
    BAS -->|"Step 3: generate analysis"| LLM_BUILD
    LLM_BUILD -->|"enriched analysis"| BAS
    BAS -->|"get/save turns"| CS
    BAS -->|"BuildAnalysisResponse"| BR
    BR -->|"JSON / SSE"| User

    HR -->|"health check"| User
```

---

## 2. Request Sequence — Text Query Happy Path

```mermaid
sequenceDiagram
    actor User
    participant API as FastAPI<br/>/api/v1/query
    participant GE as Guardrails Engine
    participant NeMo as NeMo Guardrails
    participant RAG as RAG Service
    participant CS as Conversation Store
    participant VS as ChromaDB
    participant AODA as Albion Data API
    participant LLM as OpenAI gpt-4o-mini
    participant DB as MongoDB

    User->>API: POST /api/v1/query {"query": "...", "session_id": null}
    API->>GE: check_guardrails(query)

    Note over GE: Deterministic fast-path
    GE->>GE: _normalize_query()
    GE->>GE: language check
    GE->>GE: keyword filters (injection, programming,<br/>evasion, RMT, off-topic)

    GE->>NeMo: generate_async(query)
    NeMo-->>GE: response string
    GE-->>API: GuardrailsResult(allowed=True)

    API->>RAG: run_rag_chain(QueryRequest)
    RAG->>CS: prepare_session_for_message(session_id, query)
    CS->>DB: upsert ChatSession + update title
    CS-->>RAG: ChatSession

    RAG->>CS: get_recent_turns(session_id)
    CS->>DB: find last 5 turns
    CS-->>RAG: list[ConversationTurn]

    RAG->>RAG: _detect_query_type()
    RAG->>RAG: _detect_game_mode()

    alt query_type == MARKET
        RAG->>AODA: GET /stats/prices/{item_ids}
        AODA-->>RAG: list[MarketEntry]
    end

    RAG->>VS: retriever.invoke(query)
    VS-->>RAG: list[Document] (top-4 chunks)

    RAG->>LLM: system + history + wiki context + market data + question
    LLM-->>RAG: answer text

    RAG->>CS: save_turn(ConversationTurn)
    CS->>DB: insert turn

    RAG-->>API: AgentResponse
    API-->>User: 200 OK JSON
```

---

## 3. Request Sequence — Streaming Query (SSE)

```mermaid
sequenceDiagram
    actor User
    participant API as FastAPI<br/>/api/v1/query/stream
    participant GE as Guardrails Engine
    participant RAG as RAG Service
    participant CS as Conversation Store
    participant LLM as OpenAI gpt-4o-mini
    participant DB as MongoDB

    User->>API: POST /api/v1/query/stream {"query": "...", "session_id": "..."}
    API->>GE: check_guardrails(query)
    GE-->>API: GuardrailsResult(allowed=True)

    API-->>User: 200 OK text/event-stream
    API-->>User: event: start

    API->>RAG: stream_rag_events(QueryRequest)
    RAG->>CS: prepare_session_for_message()
    CS->>DB: upsert ChatSession
    RAG->>CS: get_recent_turns()
    CS->>DB: find last 5 turns

    loop token streaming
        RAG->>LLM: prompt (streaming)
        LLM-->>RAG: token chunk
        RAG-->>API: event: token {"content": "..."}
        API-->>User: event: token {"content": "..."}
    end

    RAG->>CS: save_turn(ConversationTurn)
    CS->>DB: insert turn
    RAG-->>API: event: end
    API-->>User: event: end
```

---

## 4. Request Sequence — Vision Analysis (General)

```mermaid
sequenceDiagram
    actor User
    participant API as FastAPI<br/>/api/v1/analyze/stream
    participant GE as Guardrails Engine
    participant VIS as Vision Service<br/>gpt-4o-mini
    participant CS as Conversation Store
    participant DB as MongoDB

    User->>API: POST /api/v1/analyze/stream (file + question? + session_id?)
    API->>API: validate media type + file size (max 5 MB)

    opt question provided
        API->>GE: check_guardrails(question)
        GE-->>API: GuardrailsResult(allowed=True)
    end

    API-->>User: 200 OK text/event-stream
    API-->>User: event: start

    API->>VIS: stream_analyze_image(bytes, media_type, question, session_id)
    VIS->>CS: prepare_session_for_message()
    CS->>DB: upsert ChatSession

    loop token streaming
        VIS->>VIS: base64 encode image
        VIS->>VIS: multimodal LLM call (streaming)
        VIS-->>API: event: token {"content": "..."}
        API-->>User: event: token {"content": "..."}
    end

    VIS->>CS: save_turn(ConversationTurn, query_type="vision")
    CS->>DB: insert turn

    VIS-->>API: event: end
    API-->>User: event: end
```

---

## 4b. Request Sequence — Build Analysis (Multimodal RAG)

```mermaid
sequenceDiagram
    actor User
    participant API as FastAPI<br/>/api/v1/analyze/build/stream
    participant BAS as Build Analysis Service<br/>gpt-4o (multimodal RAG)
    participant CS as Conversation Store
    participant VS as ChromaDB
    participant AODA as Albion Online Data API
    participant DB as MongoDB

    User->>API: POST /api/v1/analyze/build/stream (file + question? + session_id?)
    API->>API: validate media type + file size (max 5 MB)
    API-->>User: 200 OK text/event-stream
    API-->>User: event: start

    API->>BAS: stream_analyze_build(bytes, media_type, question, session_id)
    BAS->>CS: prepare_session_for_message()
    CS->>DB: upsert ChatSession

    Note over BAS: Step 1 — Extract items from image
    BAS->>BAS: encode image + prompt: "List all items in this build"
    BAS->>BAS: LLM call (multimodal)
    BAS-->>BAS: Item list: ["T7 Battleaxe", "T6 Knight Armor", ...]

    Note over BAS: Step 2 — Fetch market prices
    loop each item
        BAS->>AODA: GET /stats/prices/{item_id}
        AODA-->>BAS: MarketEntry (prices across cities)
    end

    BAS->>VS: retriever.invoke("build analysis " + item_names)
    VS-->>BAS: Wiki context (build guides, cost-efficiency)

    Note over BAS: Step 3 — Generate enriched analysis
    loop streaming analysis
        BAS->>BAS: LLM prompt [image + item prices + wiki context]
        BAS-->>API: event: token {"content": "..."}
        API-->>User: event: token {"content": "..."}
    end

    BAS->>CS: save_turn(ConversationTurn, query_type="build_analysis")
    CS->>DB: insert turn

    BAS-->>API: event: end
    API-->>User: event: end
```

---

## 5. Request Sequence — Blocked Query

```mermaid
sequenceDiagram
    actor User
    participant API as FastAPI<br/>/api/v1/query
    participant GE as Guardrails Engine

    User->>API: POST /api/v1/query {"query": "write python code..."}
    API->>GE: check_guardrails(query)

    Note over GE: Deterministic fast-path
    GE->>GE: keyword match → PROGRAMMING_KEYWORDS
    GE-->>API: GuardrailsResult(allowed=False, refusal_message="...")

    API-->>User: 422 Unprocessable Entity<br/>{"detail": "I'm an in-game Albion Online advisor..."}
```

---

## 6. RAG Pipeline — Flow Diagram

```mermaid
flowchart TD
    A([User Query + session_id]) --> B[check_guardrails]
    B -->|blocked| C([422 Refusal Response])
    B -->|allowed| D[prepare_session_for_message\nMongoDB upsert ChatSession]

    D --> E[get_recent_turns\nlast 5 turns from MongoDB]
    E --> F[_detect_query_type]

    F -->|MARKET| G[fetch_market_prices\nAlbion Online Data API]
    F -->|BUILD / BIOME\nDESTINY_BOARD / GENERAL| H[Skip market fetch]

    G --> I{Active listings?}
    I -->|Yes| J[Format market context]
    I -->|No| K[No listings message]

    H --> L[get_retriever\nChromaDB similarity search]
    J --> L
    K --> L

    L --> M[Top-4 wiki document chunks]
    M --> N[Build prompt\nsystem + conversation history\n+ wiki context + market context + question]
    N --> O{Streaming?}

    O -->|No| P[OpenAI gpt-4o-mini\nrun_rag_chain]
    O -->|Yes| Q[OpenAI gpt-4o-mini\nstream_rag_events · SSE tokens]

    P --> R[save_turn · MongoDB]
    Q --> R

    R --> S([AgentResponse / SSE event stream])
```

---

## 7. Clean Architecture — Layer Diagram

```mermaid
graph LR
    subgraph API["API Layer"]
        EP["api/v1/query.py\nPOST /query\nPOST /query/stream"]
        SP["api/v1/sessions.py\nCRUD /sessions"]
        AP["api/v1/analyze.py\nPOST /analyze\nPOST /analyze/stream"]
        BP["api/v1/analyze.py\nPOST /analyze/build\nPOST /analyze/build/stream"]
        HP["api/v1/health.py\nGET /health"]
        CLI2["cli/client.py\nCLI Client"]
    end

    subgraph Core["Core Layer"]
        SVC["core/services/rag_service.py\nRAG Business Logic"]
        VSVC["core/services/vision_service.py\nVision Business Logic\ngpt-4o-mini"]
        BASVC["core/services/build_analysis_service.py\nBuild Analysis Logic\ngpt-4o + RAG"]
        DOM["core/domain/models.py\nQueryRequest · AgentResponse\nVisionResponse · BuildAnalysisResponse\nChatSession · ConversationTurn"]
        CFG["core/config/\nsettings · constants\nkeywords · albion_config"]
    end

    subgraph Infra["Infrastructure Layer"]
        VS2["infrastructure/vector_store.py\nChromaDB"]
        ALB["infrastructure/albion_api.py\nHTTP Client"]
        CS2["infrastructure/conversation_store.py\nMongoDB · motor"]
    end

    subgraph Guard["Guardrails Layer"]
        ENG["guardrails/engine.py\nNeMo + Keyword Filters"]
    end

    EP --> ENG
    AP --> ENG
    BP --> BASVC
    EP --> SVC
    AP --> VSVC
    HP --> CFG
    SVC --> VS2
    SVC --> ALB
    SVC --> CS2
    VSVC --> CS2
    BASVC --> CS2
    BASVC --> VS2
    BASVC --> ALB
    SVC --> DOM
    VSVC --> DOM
    BASVC --> DOM
    SP --> CS2
    SP --> DOM
    EP --> DOM
    ENG --> DOM
    ENG --> CFG
    SVC --> CFG
    VSVC --> CFG
    BASVC --> CFG
    VS2 --> CFG
    ALB --> CFG
    ALB --> DOM
    CLI2 --> CFG
```
