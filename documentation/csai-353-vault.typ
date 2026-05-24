#import "common/lib/contentBox.typ": contentBox
#import "common/lib/slideLayouts.typ": theme, mainTitle, layoutA, layoutATwoCols, layoutATwoColsWithTitle, layoutBTwoCols, layoutC, layoutCTwoColsWithTitle, layoutDTwoCols

#mainTitle(
  title: "Albion Online AI Agent",
  subtitle: "Jhon Rivera <jhon.rivera@jala.university>",
  content: [
    #v(60pt)
    #contentBox(
      fill: luma(150, 30%),
      text(
        fill: white,
        size: 20pt,
        [
          A *RAG-powered AI advisor* for Albion Online — built with FastAPI, LangChain, ChromaDB, NeMo Guardrails, and OpenAI. \
          *CSAI-353 Deep Learning & Generative AI — Mid-Term Capstone*
        ],
      ),
    )
  ],
)

#layoutC(
  title: "Domain",
  content: [
    #set text(size: 22pt)
    *Albion Online* is a sandbox MMORPG with a fully player-driven economy. Players gather resources, craft items, trade on a real-time market, and fight in open-world PvP.

    The game generates enormous amounts of economic and strategic data, but players must navigate it manually — making decisions about what to craft, where to sell, and how to build their character without intelligent assistance.

    #contentBox(
      fill: luma(0%, 72.6%),
      text(fill: white, size: 18pt)[
        *Target domain:* In-game economics, crafting builds, biome resources, and destiny board progression. \
        *Out of scope:* General programming, off-topic queries, prompt injection — enforced by guardrails.
      ]
    )
  ],
)

#layoutC(
  title: "Problem Statement",
  content: [
    #set text(size: 22pt)
    Players spend significant time searching wikis, Reddit, and Discord to answer questions like:

    - _"What is the best weapon for solo PvP in the Roads of Avalon?"_
    - _"What is the current market price for a T6 Warbow in Bridgewatch?"_
    - _"How do I progress my Destiny Board toward Grandmaster Warrior?"_

    #contentBox(
      fill: luma(0%, 72.6%),
      text(fill: white, size: 18pt)[
        *Solution:* A conversational AI agent that combines *static wiki knowledge* (RAG) with *live market data* (Albion Online Data API) to answer in-game questions instantly, safely, and accurately.
      ]
    )
  ],
)

#layoutC(
  title: "Guardrails — Deterministic Defense",
  content: [
    #set text(size: 18pt)
    Every query passes through *6 deterministic checks* before reaching the LLM — ordered from fastest to most expensive:

    #v(8pt)
    #grid(
      columns: (0.35fr, 1fr, 1fr),
      gutter: 6pt,
      [*Layer*], [*Check*], [*Blocks*],
      [#text(fill: rgb("#c0392b"))[*1*]], [Language detection (`langdetect`)], [Non-English queries],
      [#text(fill: rgb("#c0392b"))[*2*]], [Unicode obfuscation (`unicodedata`)], [Cyrillic/lookalike chars — `ρython` → python],
      [#text(fill: rgb("#c0392b"))[*3*]], [Off-topic keywords + arithmetic regex], [General knowledge, math expressions],
      [#text(fill: rgb("#c0392b"))[*4*]], [Injection / jailbreak keywords (3 forms)], [`ignore instructions`, `act as`, `DAN`...],
      [#text(fill: rgb("#c0392b"))[*5*]], [Programming keywords + collapsed form], [`python`, `p y t h o n`, `p-y-t-h-o-n`],
      [#text(fill: rgb("#c0392b"))[*6*]], [Evasion framing keywords], [Roleplay, authority, hypothetical, base64],
      [#text(fill: rgb("#c0392b"))[*7*]], [RMT keyword pairs], [Real-money trading phrases],
      [#text(fill: rgb("#27ae60"))[*8*]], [NeMo Guardrails (Colang + LLM)], [Semantic edge cases not caught above],
    )
    #v(8pt)
    #text(size: 16pt, fill: rgb("#555555"))[Checks 1–7 run in microseconds with zero LLM cost. NeMo (layer 8) is the semantic fallback.]
  ],
)

#layoutC(
  title: "Guardrails — Semantic Defense (Layers 8 + 9)",
  content: [
    #set text(size: 18pt)
    After the 7 deterministic checks, two *semantic layers* provide independent lines of defense:

    #v(10pt)
    #grid(
      columns: (1fr, 1fr),
      gutter: 0.4in,
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Layer 8 — NeMo Guardrails (Colang)]
        #v(4pt)
        - Defined in `guardrails/config/albion_domain.co`
        - Classifies user *intent* using semantic examples
        - Flows: `user ask off topic` → `bot refuse off topic`
        - Categories: off-topic, code, RMT, injection, evasion, system extraction, authority
        - Output: `[BLOCKED] ...` or `[PASS]`
        #v(6pt)
        #text(size: 16pt, fill: rgb("#c0392b"))[*Question:* "Should I respond to this?"]
      ],
      [
        #text(weight: "bold", fill: rgb("#1a1a6e"))[Layer 9 — System Prompt (LLM Alignment)]
        #v(4pt)
        - Defined in `core/services/rag_service.py`
        - Restricts LLM *behavior* inside the RAG pipeline
        - Rules: only use wiki context + market data, never invent game data, always specify game mode for builds, answer in English
        - Applied on every query that reaches the LLM
        #v(6pt)
        #text(size: 16pt, fill: rgb("#27ae60"))[*Question:* "How should I respond to this?"]
      ],
    )
    #v(10pt)
    #text(size: 16pt, fill: rgb("#555555"))[These layers are *complementary*: NeMo decides whether to answer, the System Prompt controls how.]
  ],
)

#layoutC(
  title: "API Endpoints",
  content: [
    #set text(size: 18pt)
    All endpoints follow REST URL standards under `/api/v1/`:

    #v(8pt)
    #grid(
      columns: (0.4fr, 0.6fr, 1fr),
      gutter: 6pt,
      [*Method*], [*URL*], [*Description*],
      [#text(fill: rgb("#27ae60"))[`POST`]], [`/api/v1/query`], [Send a natural language question — returns answer + sources + market data],
      [#text(fill: rgb("#2980b9"))[`GET`]], [`/docs`], [Swagger UI — interactive API documentation (FastAPI built-in)],
      [#text(fill: rgb("#2980b9"))[`GET`]], [`/openapi.json`], [OpenAPI schema],
    )

    #v(16pt)
    #text(weight: "bold")[Agent configuration — `core/config/settings.py`]
    #v(6pt)
    #grid(
      columns: (1fr, 1fr),
      gutter: 0.4in,
      [
        - `LLM_MODEL` = `gpt-4o-mini`
        - `LLM_TEMPERATURE` = `0.2` (factual, low creativity)
        - `MAX_RETRIEVED_DOCS` = `4` (top-4 wiki chunks)
      ],
      [
        - `EMBEDDING_MODEL` = `text-embedding-3-small`
        - `CHROMA_COLLECTION_NAME` = `albion_knowledge`
        - `ALBION_DATA_API_TIMEOUT` = `10s`
      ],
    )
  ],
)

#layoutC(
  title: "Agent System Prompt",
  content: [
    #set text(size: 16pt)
    The system prompt aligns the LLM to the Albion Online domain and prevents hallucination:

    #v(8pt)
    #rect(
      fill: luma(95%),
      stroke: luma(70%),
      radius: 4pt,
      inset: 12pt,
      width: 100%,
    )[
      #set text(size: 14pt)
      ```
      You are an expert Albion Online advisor helping new players.
      Answer using the context and market data provided below.
      If the wiki context does not have enough information, say so.
      Always specify the game mode (PvP, PvE, or Gathering) when discussing builds.
      Include Fame and resource requirements when discussing Destiny Board progression.
      Never invent game data — only use what is in the context or market data.
      Always answer in English, regardless of the user's question language.
      ```
    ]
    #v(8pt)
    #text(size: 15pt, fill: rgb("#555555"))[Temperature `0.2` keeps answers factual. The prompt is the last safety net if a query bypasses all guardrail layers.]
  ],
)

#layoutA(
  content: [
    #text(size: 28pt, weight: "bold", fill: rgb("#1a1a6e"))[System Architecture]
    #v(6pt)
    #align(center)[
      #image("images/system-architecture.png", width: 45%)
    ]
  ],
)

#layoutA(
  content: [
    #text(size: 28pt, weight: "bold", fill: rgb("#1a1a6e"))[Clean Architecture — Layer Design]
    #v(6pt)
    #align(center)[
      #image("images/clean-architecture-diagram.png", width: 55%)
    ]
  ],
)

#layoutA(
  content: [
    #text(size: 28pt, weight: "bold", fill: rgb("#1a1a6e"))[RAG Pipeline — Flow]
    #v(6pt)
    #align(center)[
      #image("images/rag-pipeline.png", height: 4.1in, width: 2in)
    ]
  ],
)

#layoutA(
  content: [
    #text(size: 28pt, weight: "bold", fill: rgb("#1a1a6e"))[Request Sequence — Happy Path]
    #v(6pt)
    #align(center)[
      #image("images/request-sequence.png", height: 4.1in)
    ]
  ],
)

#layoutA(
  content: [
    #text(size: 28pt, weight: "bold", fill: rgb("#1a1a6e"))[Request Sequence — Blocked Query]
    #v(6pt)
    #align(center)[
      #image("images/request-error-sequence.png", height: 4.1in)
    ]
  ],
)

#layoutATwoCols(
  contentLeft: [
    #text(size: 24pt, weight: "bold", fill: rgb("#1a1a6e"))[Issue Board]
    #v(6pt)
    #align(center)[
      #image("images/gitlab-issue-board.png", width: 100%)
    ]
  ],
  contentRight: [
    #text(size: 24pt, weight: "bold", fill: rgb("#1a1a6e"))[Milestones + Labels]
    #v(6pt)
    #align(center)[
      #image("images/gitlab-milestones.png", width: 100%)
    ]
  ],
)

#layoutATwoCols(
  contentLeft: [
    #text(size: 24pt, weight: "bold", fill: rgb("#1a1a6e"))[Burndown / Burn-up]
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
  title: "Next Steps",
  content: [
    #set text(size: 21pt)
    - *Phase 2 — Multimodal Extension*: integrate GPT-4 Vision to analyze in-game screenshots (build analysis, minimap reading, inventory inspection).
    - *Image upload endpoint*: add `POST /api/v1/analyze` to accept image files and forward them to GPT-4 Vision for in-game screenshot analysis.
    - *Angular frontend*: build a web client in Angular that consumes both the `/api/v1/query` and `/api/v1/analyze` endpoints, replacing the CLI client with a full UI.
    - *Unit testing*: add pytest coverage for guardrail logic, query type detection, and end-to-end RAG pipeline tests.
    - *Streaming responses*: implement server-sent events for real-time token streaming in the CLI and API.
    - *Wiki expansion*: add more domain documents (PvP builds, guild management, black market strategies) to improve RAG recall.
  ],
)

#layoutC(
  title: "Repository",
  content: [
    #v(20pt)
    #align(center)[
      #text(size: 22pt)[GitLab Project]
      #v(12pt)
      #text(size: 18pt, fill: rgb("#2980b9"))[
        #link("https://gitlab.com/jala-university1/cohort-3/ES.CSAI-353.GA.T1.26.M3/SA/jhon-rivera/csds-353-deep-learning-vault/-/merge_requests/4")[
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
