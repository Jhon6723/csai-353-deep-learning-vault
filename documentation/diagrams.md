# Albion Online AI Agent — Architecture Diagrams

## 1. System Architecture (C4 — Container Level)

```mermaid
graph TB
    User(["User\n(CLI or HTTP client)"])

    subgraph Container["Albion Online AI Agent · Docker Container"]
        CLI["CLI Client\napp.cli.client"]
        API["FastAPI\nPOST /api/v1/query"]
        GE["Guardrails Engine\napp.guardrails.engine"]
        RAG["RAG Service\napp.core.services.rag_service"]
        VS["Vector Store\nChromaDB · all-MiniLM-L6-v2"]
        LLM["LLM\nOpenAI gpt-4o-mini"]
    end

    AODA["Albion Online\nData API\n(external)"]

    User -->|"question (HTTP POST)"| API
    User -->|"interactive prompt"| CLI
    CLI -->|"HTTP POST"| API
    API -->|"query string"| GE
    GE -->|"GuardrailsResult"| API
    API -->|"QueryRequest"| RAG
    RAG -->|"similarity search"| VS
    RAG -->|"fetch prices"| AODA
    RAG -->|"prompt + context"| LLM
    LLM -->|"answer text"| RAG
    RAG -->|"AgentResponse"| API
    API -->|"JSON response"| User
```

---

## 2. Request Sequence — Happy Path

```mermaid
sequenceDiagram
    actor User
    participant API as FastAPI<br/>/api/v1/query
    participant GE as Guardrails Engine
    participant NeMo as NeMo Guardrails
    participant RAG as RAG Service
    participant VS as ChromaDB
    participant AODA as Albion Data API
    participant LLM as OpenAI LLM

    User->>API: POST /api/v1/query {"query": "..."}
    API->>GE: check_guardrails(query)

    Note over GE: Deterministic fast-path
    GE->>GE: _normalize_query()
    GE->>GE: language check
    GE->>GE: keyword filters (injection, programming,<br/>evasion, RMT, off-topic)

    GE->>NeMo: generate_async(query)
    NeMo-->>GE: response string
    GE-->>API: GuardrailsResult(allowed=True)

    API->>RAG: run_rag_chain(QueryRequest)
    RAG->>RAG: _detect_query_type()
    RAG->>RAG: _detect_game_mode()

    alt query_type == MARKET
        RAG->>AODA: GET /stats/prices/{item_ids}
        AODA-->>RAG: list[MarketEntry]
    end

    RAG->>VS: retriever.invoke(query)
    VS-->>RAG: list[Document] (top-4 chunks)

    RAG->>LLM: prompt + wiki context + market data
    LLM-->>RAG: answer text

    RAG-->>API: AgentResponse
    API-->>User: 200 OK JSON
```

---

## 3. Request Sequence — Blocked Query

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

## 4. RAG Pipeline — Flow Diagram

```mermaid
flowchart TD
    A([User Query]) --> B[check_guardrails]
    B -->|blocked| C([422 Refusal Response])
    B -->|allowed| D[_detect_query_type]

    D -->|MARKET| E[fetch_market_prices\nAlbion Online Data API]
    D -->|BUILD / BIOME\nDESTINY_BOARD / GENERAL| F[Skip market fetch]

    E --> G{Active listings?}
    G -->|Yes| H[Format market context]
    G -->|No| I[No listings message]

    F --> J[get_retriever\nChromaDB similarity search]
    H --> J
    I --> J

    J --> K[Top-4 wiki document chunks]
    K --> L[Build prompt\nsystem + wiki context\n+ market context + question]
    L --> M[OpenAI gpt-4o-mini]
    M --> N([AgentResponse\nanswer + sources + market_data])
```

---

## 5. Clean Architecture — Layer Diagram

```mermaid
graph LR
    subgraph API["API Layer"]
        EP["api/v1/query.py\nFastAPI Router"]
        CLI2["cli/client.py\nCLI Client"]
    end

    subgraph Core["Core Layer"]
        SVC["core/services/rag_service.py\nBusiness Logic"]
        DOM["core/domain/models.py\nPydantic Models"]
        CFG["core/config/\nsettings · constants\nkeywords · albion_config"]
    end

    subgraph Infra["Infrastructure Layer"]
        VS2["infrastructure/vector_store.py\nChromaDB"]
        ALB["infrastructure/albion_api.py\nHTTP Client"]
    end

    subgraph Guard["Guardrails Layer"]
        ENG["guardrails/engine.py\nNeMo + Keyword Filters"]
    end

    EP --> ENG
    EP --> SVC
    SVC --> VS2
    SVC --> ALB
    SVC --> DOM
    EP --> DOM
    ENG --> DOM
    ENG --> CFG
    SVC --> CFG
    VS2 --> CFG
    ALB --> CFG
    ALB --> DOM
    CLI2 --> CFG
```
