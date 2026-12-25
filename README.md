# CampusRAG – AI College Knowledge Assistant

A college-specific AI knowledge assistant that retrieves relevant **official** institutional information (website pages, notices, circulars, PDFs) and gives **grounded answers with verifiable source references**, using Retrieval-Augmented Generation (RAG).

> **Project status: Ingestion prototype implemented.** The Issue 04 PDF-to-Chroma prototype has been tested with a two-page PVG SY B.Tech academic calendar. Other features remain planned unless marked otherwise in the [Project Status](#19-project-status) section. No deployment URLs or credentials exist yet.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Key Features](#2-key-features)
3. [Technology Stack](#3-technology-stack)
4. [Project Structure](#4-project-structure)
5. [Team Division](#5-team-division)
6. [Development Issue Flow](#6-development-issue-flow)
7. [Architecture Overview](#7-architecture-overview)
8. [API Endpoints Reference](#8-api-endpoints-reference)
9. [Frontend Pages and Routes](#9-frontend-pages-and-routes)
10. [Key Components](#10-key-components)
11. [Database Design](#11-database-design)
12. [RAG and LLM Integration](#12-rag-and-llm-integration)
13. [Evaluation and Testing](#13-evaluation-and-testing)
14. [Development Workflow](#14-development-workflow)
15. [Getting Started](#15-getting-started)
16. [Environment Variables and Security](#16-environment-variables-and-security)
17. [Important Architecture Decisions](#17-important-architecture-decisions)
18. [Resources](#18-resources)
19. [Project Status](#19-project-status)
20. [License](#20-license)

---

## 1. Project Overview

### Problem statement

Students and faculty need information such as exam schedules, exam rules, syllabus, academic calendars, circulars, attendance requirements, department and faculty details, admission information and announcements. This information is spread across many college website pages and PDF notices. Finding one answer often means opening several pages and reading long documents.

A plain chatbot is not a good fix: a general LLM does not know the college's rules and may **invent** answers (hallucination), which is dangerous for things like attendance or exam rules.

### Solution

CampusRAG answers questions **only from the college knowledge base**. For every question it:

1. Converts the question into an embedding (a vector of numbers that captures meaning).
2. Searches the knowledge base (ChromaDB) for the most similar document chunks.
3. Sends those chunks, as context, to the LLM (Google Gemini).
4. Generates an answer based on that context.
5. Shows the answer together with the supporting document name, page number and URL.

If the knowledge base does not contain enough information, CampusRAG says so instead of guessing.

### Objectives

- Build a searchable knowledge base from official college sources (website + PDFs).
- Retrieve relevant information using semantic search.
- Generate grounded answers and reduce (not eliminate) hallucination.
- Preserve full traceability from original source to displayed citation.
- Handle "information not available" and unrelated questions properly.
- Provide a user-friendly web interface and a simple admin interface for documents.
- Measure retrieval and answer quality with a test dataset.

### Concepts demonstrated

Retrieval-Augmented Generation, LLMs, NLP, text embeddings, vector databases, semantic search, web scraping, PDF processing/OCR, REST APIs, full-stack web development.

---

## 2. Key Features

Status legend: **Planned** = designed but not built. **Prototype** = an early working implementation. **Implemented** = complete for the stated feature scope.

### Core features

| Feature | Description | Status |
|---------|-------------|--------|
| Website scraping | Collect public college web pages (respecting access policy) | Planned |
| PDF ingestion | Prototype: extract text per page from local PDFs, keeping 1-based page numbers | Prototype |
| OCR fallback | Tesseract OCR only for scanned PDFs that have no text layer | Planned |
| Cleaning and chunking | Prototype: split extracted text into overlapping metadata-rich chunks | Prototype |
| Vector knowledge base | Prototype: persistent ChromaDB collection with explicit embeddings and stable chunk IDs | Prototype |
| Semantic retrieval | Prototype: active-chunk Top-K search with optional relevance threshold | Prototype |
| Grounded answers | Prototype: Gemini answers using only retrieved context | Prototype |
| Source citations | Prototype: document name, page, and URL from retrieved metadata | Prototype |
| Insufficient-information handling | Prototype: prompt fallback and optional relevance threshold | Prototype |
| Chat interface | React chat UI with loading and error states | Planned |
| Suggested questions | Clickable starter questions | Planned |
| Chat sessions and history | Stored in PostgreSQL | Planned |
| Admin document management | Upload, list, deactivate, re-index documents | Planned |
| Evaluation toolkit | Test question set + retrieval/answer metrics | Planned |

### Optional / stretch features (only if time permits)

| Feature | Status |
|---------|--------|
| Streaming responses (token by token) | Optional |
| Thumbs up/down feedback on answers | Optional |
| Hybrid search (keyword + vector) | Optional |
| Re-ranking of retrieved chunks | Optional |
| Faculty-specific view | Optional, needs a team decision (see [Open decisions](#open-decisions)) |

---

## 3. Technology Stack

### Frontend
- **React** – UI library
- **Vite** – build tool and dev server
- **Tailwind CSS** – styling
- **React Router DOM** – client-side routing

### Backend
- **Python 3.11+** – language (3.12 recommended; check library compatibility first)
- **FastAPI** – REST API framework
- **Uvicorn** – ASGI server
- **Pydantic** – request/response validation
- **SQLAlchemy** *(recommended)* – ORM for PostgreSQL

### AI and RAG
- **Google GenAI SDK** – Gemini answer generation for the prototype
- **Google Gemini API** – answer generation (model name is configurable)
- **Embedding model** – configurable, see below
- **ChromaDB** – vector database (persistent local mode)

### Data stores
- **ChromaDB** – chunk text, embeddings and source metadata (for retrieval)
- **PostgreSQL** – application data: sessions, messages, document registry, ingestion jobs

### Ingestion
- **Requests** + **BeautifulSoup** – fetch and parse web pages
- **PyMuPDF** – PDF text and page information
- **Tesseract OCR** (via `pytesseract`) – optional, scanned PDFs only
- **Python** – cleaning, chunking, metadata

### Development tools
- Git, GitHub, VS Code, Python virtual environment (`venv`), npm

### Embedding model options (recommendation, not a confirmed decision)

The Gemini *generation* model and an *embedding* model are separate things. The **same embedding model must be used for indexing documents and for embedding user questions**. If you change the embedding model, you must re-build the whole index.

| Option | Runs | Cost | Pros | Cons |
|--------|------|------|------|------|
| `BAAI/bge-small-en-v1.5` (sentence-transformers) | Local (CPU is fine) | Free | Good retrieval quality for its size, small, no API limits, works offline | English-focused, first run downloads the model |
| `sentence-transformers/all-MiniLM-L6-v2` | Local | Free | Very small and fast, easy to start with | Slightly weaker retrieval than BGE |
| `BAAI/bge-m3` | Local (heavier) | Free | Multilingual (useful if notices are in Hindi/Marathi) | Larger, slower on CPU |
| Gemini embedding model (e.g. `gemini-embedding-001`) | Cloud API | Free tier / paid, subject to quotas | Strong quality, same provider as the LLM | Needs internet, rate limits, API dependency during indexing |

**Suggested starting point:** `BAAI/bge-small-en-v1.5` locally, with the provider and model name set in `.env`. Compare it against a second option during evaluation (Issue #20) and then freeze the choice. Check each provider's documentation for current model names and limits before use.

All options work with ChromaDB because ChromaDB just stores vectors. Pass the embeddings explicitly from our own `embedding_model.py` wrapper instead of relying on Chroma's default embedder, so that indexing and querying always use the same model.

---

## 4. Project Structure

```text
CampusRAG/
│
├── Backend/                         # FastAPI modular monolith
│   ├── main.py                      # App entry: creates FastAPI app, CORS, includes routers
│   │
│   ├── api/                         # HTTP layer only (thin routers)          [M3]
│   │   ├── chat.py                  # POST /api/chat
│   │   ├── sessions.py              # chat sessions + history
│   │   ├── documents.py             # admin document endpoints
│   │   └── health.py                # health check
│   │
│   ├── schemas/                     # Pydantic request/response models        [M3, contract shared]
│   ├── services/                    # Business logic called by routers        [M3]
│   │   ├── chat_service.py          # calls rag.pipeline.answer(), saves messages
│   │   └── document_service.py      # upload, register, trigger ingestion
│   ├── database/                    # PostgreSQL                              [M3]
│   │   ├── connection.py
│   │   ├── models.py
│   │   └── repositories.py
│   │
│   ├── ingestion/                   # OFFLINE flow: build the knowledge base  [M1]
│   │   ├── web_scraper.py
│   │   ├── pdf_extractor.py
│   │   ├── ocr.py
│   │   ├── cleaner.py
│   │   ├── chunker.py
│   │   ├── metadata.py              # metadata schema + helpers (shared contract)
│   │   └── indexer.py               # chunks -> embeddings -> ChromaDB
│   │
│   ├── embeddings/
│   │   └── embedding_model.py       # ONE wrapper used by indexing AND querying  [M1 + M2]
│   │
│   ├── vectorstore/                 #                                          [M1 writes, M2 reads]
│   │   ├── chroma_store.py          # Chroma client, add/upsert/delete
│   │   └── retriever.py             # Top-K search + threshold + filters
│   │
│   ├── rag/                         # ONLINE flow: answer a question          [M2]
│   │   ├── pipeline.py              # answer(question) -> answer + sources
│   │   ├── query_processor.py
│   │   ├── prompt_builder.py
│   │   ├── llm.py                   # Gemini wrapper (Google GenAI SDK)
│   │   └── citation_manager.py
│   │
│   ├── config/
│   │   └── settings.py              # All settings from environment (Pydantic Settings)
│   ├── utils/                       # logger, small helpers
│   │
│   ├── scripts/                     # Command-line entry points               [M1]
│   │   ├── run_scraper.py           # Step 1: scrape pages / download PDFs
│   │   └── build_index.py           # Step 2: clean -> chunk -> embed -> store
│   │
│   ├── tests/                       # pytest (each member tests own module)
│   ├── data/                        # git-ignored except .gitkeep
│   │   ├── raw/{web_pages,pdfs}/
│   │   ├── cleaned/
│   │   └── processed/               # chunk JSON + metadata
│   ├── chroma_db/                   # persistent vector DB (git-ignored)
│   ├── requirements.txt
│   └── .env.example
│
├── Frontend/                        # React + Vite app                        [M3]
│   ├── public/
│   ├── src/
│   │   ├── components/              # chat, sources, admin, common UI
│   │   ├── pages/                   # route-level pages
│   │   ├── layouts/
│   │   ├── services/                # API client (axios/fetch wrappers)
│   │   ├── hooks/
│   │   ├── context/                 # session state
│   │   ├── utils/
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── .env.example
│
├── evaluation/                      #                                          [M2]
│   ├── questions.json               # test questions + expected sources
│   ├── run_evaluation.py
│   └── evaluation_results/          # generated reports (committed only when final)
│
├── docs/                            # architecture, UML, presentation, report
├── issues/                          # one markdown file per development issue
├── .gitignore
└── README.md
```

### What changed from the original rough idea, and why

| Change | Reason |
|--------|--------|
| Removed Streamlit `app.py` and `ui/` | Final frontend is React + Vite, separate from FastAPI |
| Added `Backend/` and `Frontend/` top-level split | Keeps React and FastAPI independent |
| Added `api/`, `services/`, `schemas/`, `database/` | Needed for FastAPI + PostgreSQL. `api/` stays thin; logic lives in `services/` |
| Merged `config/` into one `settings.py` | One file is enough; avoids empty packages |
| Added `ocr.py`, `metadata.py`, `indexer.py` to `ingestion/` | OCR is a separate optional step; metadata is a shared contract; indexer is the "last step" of ingestion |
| Kept `scripts/` | Ingestion is run on demand (command line or admin upload), not on every user question |
| Dropped `faculty.py` / separate faculty UI | Not a confirmed requirement; see [Open decisions](#open-decisions) |

---

## 5. Team Division

Each member owns **one major technical module + testing + documentation + integration responsibility**. All three must be able to explain the whole system in the viva.

### Member 1 – Data Engineering and Knowledge Base
**Name:** `<to be filled>`

Owns `Backend/ingestion/`, `Backend/scripts/`, `Backend/vectorstore/chroma_store.py`, `Backend/data/`.

- Identify official sources; collect website pages, PDFs and notices
- Web scraping (respecting robots.txt and site policy), PDF download
- PDF text extraction with page numbers; OCR only for scanned PDFs
- Cleaning, header/footer and duplicate removal
- Chunking with metadata; embedding generation; ChromaDB indexing
- Document updates, old/outdated document handling
- Maintain source info: document name, page, date, URL
- Test the complete ingestion pipeline

```mermaid
flowchart LR
    A[College website / PDFs] --> B[Extraction / OCR] --> C[Cleaning] --> D[Chunking] --> E[Metadata] --> F[Embeddings] --> G[(ChromaDB)]
```

### Member 2 – RAG, AI and Evaluation
**Name:** `<to be filled>`

Owns `Backend/rag/`, `Backend/vectorstore/retriever.py`, `Backend/embeddings/` (with M1), `evaluation/`.

- Query processing and normalization, query embedding
- Similarity search, retriever, Top-K selection
- RAG pipeline, Gemini integration, prompt engineering, context management
- Hallucination reduction and "information not found" handling
- Source citation generation
- Evaluation dataset and metrics (retrieval + answer quality)

```mermaid
flowchart LR
    Q[Question] --> P[Query processing] --> E[Query embedding] --> S[(ChromaDB search)] --> C[Relevant chunks] --> X[Context builder] --> L[Gemini] --> R[Answer + sources]
```

### Member 3 – Application, Backend and Frontend
**Name:** `<to be filled>`

Owns `Frontend/`, `Backend/api/`, `Backend/services/`, `Backend/schemas/`, `Backend/database/`, `Backend/main.py`.

- React chat UI, message handling, suggested questions, loading/error states
- Source/reference display
- FastAPI REST API, validation, sessions, chat history (PostgreSQL)
- Connect the frontend to the RAG service
- Admin document upload interface
- Final UI/UX and application testing

```mermaid
flowchart LR
    S[Student] --> F[React] --> B[FastAPI] --> R[RAG system] --> B --> F --> S
```

### Shared responsibilities

| Area | Rule |
|------|------|
| Metadata schema and API schema | Agreed by all three in Phase 1 (Issue #03); changes need all three to agree |
| Embedding wrapper | Written once during the prototype; M1 and M2 both use it unchanged |
| Documentation | Each member documents their own module; README kept up to date by all |
| Viva | Each member prepares to explain the full pipeline, not only their part |

---

## 6. Development Issue Flow

The project is broken into **36 issues in 5 phases**. Full details (tasks, dependencies, acceptance criteria, expected output) are in [`ISSUES.md`](./ISSUES.md); one file per issue can be generated into `issues/`.

**M1** = Member 1, **M2** = Member 2, **M3** = Member 3, **All** = all three.

### Phase 1: Planning (All together)

| # | Title | Owner | Depends on |
|---|-------|-------|-----------|
| 01 | Repository setup and folder structure | All | – |
| 02 | Requirements, scope and data sources | All | – |
| 03 | Interface contracts (metadata, chunk, API schema) | All | 01, 02 |

### Phase 2: Basic prototype (All together)

| # | Title | Owner | Depends on |
|---|-------|-------|-----------|
| 04 | Prototype ingestion: 1 PDF → chunks → ChromaDB | All | 03 |
| 05 | Prototype query: retrieval → Gemini → answer | All | 04 |

### Phase 3: Parallel development

**Member 1 – Data pipeline**

| # | Title | Depends on |
|---|-------|-----------|
| 06 | Source inventory and document collection | 02 |
| 07 | Website scraper | 03 |
| 08 | PDF extractor with page metadata | 03 |
| 09 | OCR fallback for scanned PDFs | 08 |
| 10 | Text cleaner and de-duplication | 08 |
| 11 | Chunker with metadata attachment | 10 |
| 12 | Indexer and `build_index.py` | 11 |
| 13 | Document versioning and updates | 12 |

**Member 2 – RAG and evaluation**

| # | Title | Depends on |
|---|-------|-----------|
| 14 | Query processor | 05 |
| 15 | Retriever (Top-K, threshold, filters) | 05 |
| 16 | Prompt builder and Gemini LLM wrapper | 05 |
| 17 | Citation manager and response format | 03, 15 |
| 18 | RAG pipeline `answer()` with insufficient-info handling | 14, 15, 16, 17 |
| 19 | Evaluation dataset | 06 |
| 20 | Evaluation runner and metrics | 18, 19 |

**Member 3 – Application**

| # | Title | Depends on |
|---|-------|-----------|
| 21 | FastAPI skeleton, settings, health, CORS | 03 |
| 22 | PostgreSQL models and repositories | 21 |
| 23 | Sessions and chat API (with mocked RAG) | 22 |
| 24 | Documents / admin API | 22 |
| 25 | React shell, routing, API client | 21 |
| 26 | Chat UI | 25 |
| 27 | Source display, suggested questions, loading/error states | 26 |
| 28 | Admin UI | 24, 25 |

### Phase 4: Integration

| # | Title | Owner | Depends on |
|---|-------|-------|-----------|
| 29 | Integrate ingestion with retrieval | M1 + M2 | 12, 15 |
| 30 | Integrate RAG service with FastAPI | M2 + M3 | 18, 23 |
| 31 | End-to-end testing | All | 27, 29, 30 |
| 32 | Document update scenario test | M1 + M3 | 13, 24, 28, 31 |

### Phase 5: Final improvement

| # | Title | Owner | Depends on |
|---|-------|-------|-----------|
| 33 | Improve retrieval and answers using evaluation results | M2 (+M1) | 20, 31 |
| 34 | UI polish and error handling | M3 | 31 |
| 35 | Test with real college data | M1 (+All) | 31 |
| 36 | Documentation, report, demo and viva preparation | All | 33, 34, 35 |

---

## 7. Architecture Overview

### 7.1 Overall system

```mermaid
flowchart TB
    subgraph Offline["Offline: knowledge base building (Member 1)"]
        W[College website] --> SC[Scraper]
        P[Official PDFs] --> EX[PDF extractor]
        EX -. scanned PDF .-> OCR[OCR]
        SC --> CL[Cleaner]
        EX --> CL
        OCR --> CL
        CL --> CH[Chunker + metadata]
        CH --> EM1[Embedding model]
        EM1 --> CD[(ChromaDB)]
    end

    subgraph Online["Online: question answering"]
        ST[Student] --> RE[React frontend - Member 3]
        RE <--> API[FastAPI backend - Member 3]
        API --> RAG[RAG pipeline - Member 2]
        RAG --> EM2[Same embedding model]
        EM2 --> CD
        CD --> RAG
        RAG <--> GM[Gemini API]
        API <--> PG[(PostgreSQL)]
    end
```

Key idea: **ingestion (offline) and question answering (online) are separate.** They only meet at ChromaDB and at the shared embedding model.

### 7.2 Frontend architecture

```text
React app (Vite)
├── Pages        : Chat, Admin Documents, Not Found
├── Components   : ChatWindow, MessageBubble, SourceCard, SuggestedQuestions, ...
├── services/    : api.js (all backend calls in one place)
├── context/     : current session id, messages
└── Tailwind CSS for styling
```

The frontend only talks to FastAPI (`VITE_API_BASE_URL`). It never calls Gemini or ChromaDB directly, so no secret keys exist in the browser.

### 7.3 Backend architecture (modular monolith)

```mermaid
flowchart LR
    R[api/ routers] --> S[services/]
    S --> RAGP[rag.pipeline.answer]
    S --> REPO[database/repositories]
    REPO --> PG[(PostgreSQL)]
    S --> ING[ingestion.indexer]
    ING --> CD[(ChromaDB)]
    RAGP --> CD
    RAGP --> LLM[Gemini]
```

Rules: routers only validate input and call services; services contain business logic; `rag/` and `ingestion/` do not know about HTTP. This keeps each member's module testable on its own.

### 7.4 Ingestion architecture

```mermaid
flowchart TD
    A[Source: URL or PDF] --> B{Type?}
    B -->|Web page| C[Fetch with Requests + parse with BeautifulSoup]
    B -->|PDF| D[PyMuPDF text per page]
    D --> E{Text found?}
    E -->|No: scanned| F[Tesseract OCR]
    E -->|Yes| G[Cleaner]
    F --> G
    C --> G
    G --> H[Remove headers/footers/duplicates]
    H --> I[Chunker: split with overlap, keep page + source]
    I --> J[Attach metadata]
    J --> K[Embed chunks]
    K --> L[(ChromaDB upsert)]
    J --> M[(PostgreSQL: document registry)]
```

Intermediate outputs are saved in `data/raw`, `data/cleaned`, `data/processed` so each step can be inspected and re-run.

### 7.5 RAG architecture (one question)

```mermaid
sequenceDiagram
    participant U as Student
    participant F as React
    participant A as FastAPI
    participant R as RAG pipeline
    participant C as ChromaDB
    participant G as Gemini
    U->>F: Types question
    F->>A: POST /api/chat {session_id, question}
    A->>R: answer(question)
    R->>R: Clean / normalize question
    R->>C: Embed question, search Top-K (active docs only)
    C-->>R: Chunks + metadata + scores
    alt No chunk above relevance threshold
        R-->>A: "Not found in college sources", sources = []
    else Relevant chunks found
        R->>G: Prompt = rules + context chunks + question
        G-->>R: Answer
        R->>R: Build citations from the chunks used
        R-->>A: answer + sources
    end
    A->>A: Save messages in PostgreSQL
    A-->>F: JSON response
    F-->>U: Answer + source cards
```

### 7.6 Traceability chain (critical requirement)

```text
Original source (URL / PDF)
  -> Extracted text (per page)
    -> Chunk (chunk_id, page, source)
      -> Embedding (stored with the same chunk_id in ChromaDB)
        -> Retrieved chunk (with score)
          -> Generated answer
            -> Displayed citation (document, page, URL)
```

Metadata is **never dropped** at any step. Citations are built from the metadata of the chunks that were actually sent to the LLM, **not** from text written by the LLM.

---

## 8. API Endpoints Reference

> Base path: `/api`. `/api/health` is implemented; the other endpoints remain planned. Interactive docs are available at `/docs` when the backend is running.

### Health

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/health` | Backend application status and version |

API errors use a consistent JSON shape: `{"code": "...", "message": "..."}`. Validation and unexpected server errors do not expose submitted values or internal details.

### Chat

| Method | Endpoint | Purpose | RAG used |
|--------|----------|---------|----------|
| POST | `/api/chat` | Ask a question, get answer + sources | Yes |

**Request**
```json
{
  "session_id": "b3f1c2e0-6d4a-4a3f-9a52-0f6c1d2e9a11",
  "question": "What is the attendance requirement for students?"
}
```

**Response (answer found)**
```json
{
  "message_id": "7c1e...",
  "session_id": "b3f1c2e0-...",
  "answer": "Students must maintain the minimum attendance stated in the rules ...",
  "answer_found": true,
  "sources": [
    {
      "chunk_id": "doc12_p3_c2",
      "document_id": "doc12",
      "document_name": "Academic Rules and Regulations",
      "page": 3,
      "source_url": "https://college.example/rules.pdf",
      "publish_date": "2025-07-01",
      "snippet": "Attendance ...",
      "score": 0.78
    }
  ]
}
```

**Response (not enough information)**
```json
{
  "message_id": "9a2b...",
  "session_id": "b3f1c2e0-...",
  "answer": "I could not find enough information about this in the available college documents.",
  "answer_found": false,
  "sources": []
}
```

> The `sources` shape above is the **integration contract** between Member 2 and Member 3. Example values are placeholders, not real college data.

### Sessions

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/sessions` | Create a new chat session |
| GET | `/api/sessions` | List sessions (for the current browser/client) |
| GET | `/api/sessions/{session_id}/messages` | Get chat history of a session |
| DELETE | `/api/sessions/{session_id}` | Delete a session and its messages |

### Documents (admin)

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/documents` | List documents with status (active / outdated / failed) |
| POST | `/api/documents` | Upload a PDF with metadata (multipart form); triggers ingestion |
| GET | `/api/documents/{document_id}` | Document details and ingestion status |
| PATCH | `/api/documents/{document_id}` | Mark active/outdated, edit metadata |
| POST | `/api/documents/{document_id}/reindex` | Re-run ingestion for one document |
| DELETE | `/api/documents/{document_id}` | Remove document and its chunks |

Document ingestion runs as a FastAPI background task and the admin UI polls the status. A task queue (Celery etc.) is **not** used.

### Optional

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/messages/{message_id}/feedback` | Thumbs up/down |
| GET | `/api/suggested-questions` | Suggested starter questions (can also be a static list in React) |

**Admin protection:** document endpoints must not be public. The mechanism (simple admin API key vs. login) is an [open decision](#open-decisions).

---

## 9. Frontend Pages and Routes

| Page | Route | Access | Main components |
|------|-------|--------|-----------------|
| Chat (home) | `/` | Public | ChatWindow, MessageList, MessageInput, SuggestedQuestions, SourcePanel |
| Chat history | `/history` *(optional)* | Public | SessionList |
| Admin – documents | `/admin/documents` | Admin | DocumentTable, UploadForm, StatusBadge |
| Admin – document detail | `/admin/documents/:id` | Admin | DocumentDetail, ReindexButton |
| Not found | `*` | Public | NotFound |

All pages are **Planned**.

---

## 10. Key Components

### Frontend

| Component | Purpose |
|-----------|---------|
| `ChatWindow` | Main container for a conversation |
| `MessageBubble` | Student or assistant message |
| `SourceCard` | One citation: document name, page, date, link/snippet |
| `SuggestedQuestions` | Clickable starter questions |
| `LoadingIndicator` / `ErrorMessage` | Loading and error states |
| `NoAnswerNotice` | Special display when `answer_found = false` |
| `DocumentTable`, `UploadForm` | Admin document management |
| `services/api.js` | All HTTP calls to the backend |

### Backend

| Module | Purpose | Owner |
|--------|---------|-------|
| `ingestion/web_scraper.py` | Fetch and parse allowed web pages | M1 |
| `ingestion/pdf_extractor.py` | Text + page numbers from PDFs | M1 |
| `ingestion/ocr.py` | OCR for scanned pages only | M1 |
| `ingestion/cleaner.py` | Normalize text, remove noise and duplicates | M1 |
| `ingestion/chunker.py` | Split text into overlapping chunks, keep metadata | M1 |
| `ingestion/indexer.py` | Embed chunks and write to ChromaDB | M1 |
| `embeddings/embedding_model.py` | Single embedding wrapper (configurable model) | M1 + M2 |
| `vectorstore/chroma_store.py` | Chroma client and write operations | M1 |
| `vectorstore/retriever.py` | Top-K search, threshold, active-document filter | M2 |
| `rag/query_processor.py` | Clean/normalize the question | M2 |
| `rag/prompt_builder.py` | Build grounded prompt from chunks | M2 |
| `rag/llm.py` | Gemini call via LangChain | M2 |
| `rag/citation_manager.py` | Build source list from retrieved chunk metadata | M2 |
| `rag/pipeline.py` | `answer(question)` – the only function the API calls | M2 |
| `services/*` | Business logic between routers and modules | M3 |
| `database/*` | PostgreSQL connection, models, repositories | M3 |

---

## 11. Database Design

CampusRAG uses **two different stores** for two different jobs.

| | ChromaDB | PostgreSQL |
|---|----------|-----------|
| Purpose | Find text *similar in meaning* to a question | Store *structured application data* |
| Stores | Chunk text, embedding vector, chunk metadata | Sessions, messages, document records, ingestion jobs |
| Queried by | The RAG retriever (vector similarity) | FastAPI services (normal SQL) |
| Written by | Ingestion pipeline | Backend API |
| Git | `chroma_db/` ignored | Schema in code; data not committed |

### ChromaDB collection

- One collection (default name `campusrag_chunks`), distance space set to **cosine**.
- **ID:** stable chunk ID such as `{document_id}_p{page}_c{index}`, so re-indexing replaces instead of duplicating.
- **Document:** chunk text. **Embedding:** produced by our embedding wrapper.
- **Metadata** (Chroma accepts only string, int, float, bool values; no lists or null, so dates are stored as ISO strings and empty values as `""`):

| Field | Example | Notes |
|-------|---------|-------|
| `document_id` | `doc12` | Links to PostgreSQL `documents.id` |
| `document_name` | `Academic Rules and Regulations` | Shown in citation |
| `source_type` | `pdf` / `web` | |
| `source_url` | `https://...` | Original location |
| `page` | `3` | `0` or `-1` for web pages (team decides one convention) |
| `chunk_index` | `2` | Position in the document |
| `publish_date` | `2025-07-01` | If known, else `""` |
| `category` | `exam` / `attendance` / `admission` ... | Optional, helps filtering |
| `is_active` | `true` | Outdated documents set to `false` |
| `embedding_model` | `BAAI/bge-small-en-v1.5` | Detect model mismatch |
| `ocr_used` | `false` | OCR text may be less accurate |

### PostgreSQL entities (high level)

```mermaid
erDiagram
    DOCUMENTS ||--o{ INGESTION_JOBS : "processed by"
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : contains
    CHAT_MESSAGES ||--o{ MESSAGE_SOURCES : "cites"
    DOCUMENTS ||--o{ MESSAGE_SOURCES : "referenced in"

    DOCUMENTS {
        uuid id
        string name
        string source_type
        string source_url
        string file_path
        date publish_date
        string category
        string status
        int chunk_count
        datetime created_at
    }
    INGESTION_JOBS {
        uuid id
        uuid document_id
        string status
        string error_message
        datetime started_at
        datetime finished_at
    }
    CHAT_SESSIONS {
        uuid id
        datetime created_at
    }
    CHAT_MESSAGES {
        uuid id
        uuid session_id
        string role
        text content
        bool answer_found
        datetime created_at
    }
    MESSAGE_SOURCES {
        uuid id
        uuid message_id
        uuid document_id
        string chunk_id
        int page
        float score
    }
```

Exact columns will be finalised during Issue #22. The tables only *reference* chunks by `chunk_id`; the chunk text itself lives in ChromaDB. Keeping stored sources per message lets the chat history still show citations after a document is re-indexed.

---

## 12. RAG and LLM Integration

### Step by step

1. **Document embedding (offline):** each chunk is converted to a vector by the embedding model and stored in ChromaDB with its metadata.
2. **Query embedding (online):** the student's question is converted by the **same model**. Some models (e.g. BGE) recommend a short instruction prefix for queries; handle this inside `embedding_model.py` only.
3. **Similarity search:** ChromaDB returns the chunks whose vectors are closest (cosine similarity) to the question vector, filtered with `is_active = true`.
4. **Top-K retrieval:** take the best K chunks (start with K = 5, tune during evaluation).
5. **Relevance threshold:** if the best score is below `MIN_RELEVANCE_SCORE`, skip the LLM and return the "not found" response. The threshold is tuned using the evaluation set, including questions that have *no* answer.
6. **Context construction:** chunks are numbered and formatted with their document name and page. Keep within a token budget; drop the lowest-scored chunks first.
7. **Prompt engineering:** a system prompt gives strict rules (below). The question and numbered context follow.
8. **Gemini generation (via Google GenAI SDK):** low temperature for factual answers.
9. **Citation generation:** `citation_manager.py` builds the `sources` list from the metadata of the chunks sent to Gemini. If Gemini marks which context numbers it used, only those are shown; otherwise all chunks above the threshold are shown. Gemini is never trusted to invent a document name or page number.
10. **Insufficient-information handling:** two layers – (a) the retrieval threshold, (b) the prompt rule to answer "not found" if the context does not contain the answer. Both produce `answer_found = false` and an empty `sources` list.

### Prompt rules (draft)

```text
You are CampusRAG, an assistant for questions about <College Name>.
Answer ONLY using the numbered context below.
If the context does not contain the answer, reply exactly:
"I could not find enough information about this in the available college documents."
Do not use outside knowledge. Do not guess dates, numbers, fees or rules.
If sources disagree or a document looks outdated, say so.
Mention which context numbers you used, e.g. [1], [3].
Keep the answer short and clear.

Context:
[1] (Academic Rules, page 3) ...
[2] (Exam Notice, page 1) ...

Question: {question}
```

### Honest limits

Grounded prompting **reduces** hallucination; it does not remove it. The LLM can still misread context. That is why citations are always shown, so the student can check the source, and why faithfulness is measured in evaluation. Answers should be treated as help, not an official ruling.

### Configurability

The Gemini model name, embedding provider/model, K, threshold, chunk size and overlap all come from `.env` / `settings.py`. Do not hard-code them.

---

## 13. Evaluation and Testing

### Test dataset (`evaluation/questions.json`)

Each entry is written by hand from real college documents:

```json
{
  "id": "q001",
  "question": "What is the minimum attendance required to appear for exams?",
  "type": "answerable",
  "expected_documents": ["<document_id>"],
  "expected_pages": [3],
  "reference_answer": "<short answer written from the document>"
}
```

Aim for roughly 50–100 questions covering:

| Type | Purpose |
|------|---------|
| Answerable, direct | Basic retrieval |
| Same question, different wording | Robustness of semantic search |
| Multi-chunk / multi-page | Context building |
| Table or notice-style content | Chunking and extraction quality |
| **Unanswerable** (info not in KB) | Insufficient-info handling |
| **Unrelated** (not about the college) | Out-of-scope handling |
| Outdated vs. latest document | Version handling |

### Retrieval metrics (is the right chunk found?)

Define "relevant" as: the retrieved chunk is from an expected document (and page, if given).

| Metric | Meaning | Use |
|--------|---------|-----|
| **Hit rate / Recall@K** | Was at least one relevant chunk in the Top-K? | Main, simple metric |
| **Precision@K** | What fraction of the K chunks were relevant? | Shows noise in the context |
| **MRR** | Average of 1 / rank of the first relevant chunk | Shows if the right chunk is near the top |

Implementation: run the retriever only (no LLM) on all answerable questions and compute these in plain Python. This is cheap and fast, so it is run after every change to chunking, embedding model, K or threshold.

### Answer metrics (is the answer good?)

| Metric | How to measure practically |
|--------|---------------------------|
| **Faithfulness** | Is every claim supported by the retrieved context? Manual score 0/1/2 on a sample, optionally an LLM-as-judge for the whole set (verify the judge on a manual sample) |
| **Answer relevance** | Does it answer what was asked? Same scoring method |
| **Citation accuracy** | Fraction of shown citations whose document/page actually contains the supporting text (check automatically against expected sources, spot-check manually) |
| **No-answer accuracy** | For unanswerable/unrelated questions, did the system correctly say "not found"? |

Tools like RAGAS can be tried later, but the manual rubric plus simple scripts is enough, easier to explain in a viva, and does not hide the logic.

### Software testing

| Level | What | Owner |
|-------|------|-------|
| Unit tests (pytest) | Cleaner, chunker (metadata kept), citation manager, query processor | Each member for own module |
| Component tests | PDF → chunks; retriever on a small test collection; prompt builder | M1 / M2 |
| API tests | FastAPI `TestClient` with the RAG pipeline mocked | M3 |
| Integration tests | API → real RAG → ChromaDB (see [integration section](#14-development-workflow)) | All |
| Manual UI tests | Checklist: loading, error, no-answer, long answer, many sources | M3 |

Do not publish accuracy numbers in this README until they come from the real evaluation run. Results will be added to `evaluation/evaluation_results/` and summarised in the report.

---

## 14. Development Workflow

### How the three members work together

1. **Phases 1–2 together.** Finalise contracts and build the small prototype side by side (pair or mob programming). Everyone touches every stage once.
2. **Phase 3 in parallel**, each person in their own module, using the contracts:
   - M1 produces a populated ChromaDB + `processed/` JSON following the metadata schema.
   - M2 develops against a small sample collection (from the prototype) until M1's full data is ready.
   - M3 develops the API/UI against a **mock** `answer()` that returns the agreed JSON, so it does not wait for M2.
3. **Phase 4 integration** replaces the mocks with the real modules.
4. **Phase 5** improves quality using evaluation results.

### Integration contracts (must be frozen before Phase 3)

| Contract | Between | Content |
|----------|---------|---------|
| Chunk + metadata schema | M1 → M2 | Fields in [ChromaDB collection](#chromadb-collection); chunk ID format; embedding model name |
| Collection settings | M1 ↔ M2 | Collection name, cosine distance, same embedding wrapper |
| `answer()` function | M2 → M3 | `answer(question: str) -> {answer, answer_found, sources[]}` as in the [API example](#chat) |
| REST API schemas | M3 ↔ frontend | Pydantic models for chat, sessions, documents |
| Document status values | M1 ↔ M3 | `pending`, `processing`, `active`, `outdated`, `failed` |

### Integration testing approach

1. Build the index from a small, known set of documents (a "golden" set).
2. Run the evaluation retrieval metrics.
3. Call `/api/chat` with known questions and check: status 200, correct `answer_found`, sources match expected documents, messages saved in PostgreSQL.
4. Test failure cases: Gemini unavailable, ChromaDB empty, empty question, very long question.
5. Test document update: upload a new version → old one marked outdated → answers use the new one.

### Git workflow (suggested)

- Branches: `main` (stable), `dev` (integration), `feature/<issue-number>-<short-name>`.
- One issue = one branch = one pull request, reviewed by at least one other member.
- Commit messages reference the issue number, e.g. `#12 add indexer`.
- Never commit `.env`, `chroma_db/`, `data/raw/` or `node_modules/`.

---

## 15. Getting Started

> These are the **intended** setup steps. They will work only after the corresponding code exists. Update this section as Issues #01 and #21–#25 are completed.

### Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Git | latest | |
| Python | 3.11+ | Check that all pinned libraries support your version |
| Node.js + npm | LTS | For the React app |
| PostgreSQL | 15+ | Local install or Docker |
| Tesseract OCR | optional | Only if you process scanned PDFs |
| Gemini API key | – | Create at Google AI Studio (see [Resources](#18-resources)) |

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd CampusRAG
```

### 2. Backend setup

**Windows (PowerShell)**
```powershell
cd Backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```
If PowerShell blocks activation, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
To run the backend tests from `Backend/`, use `python -m pytest -q`.

**Linux / macOS**
```bash
cd Backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Open `Backend/.env` and fill in your own values (see [section 16](#16-environment-variables-and-security)).

### 3. PostgreSQL setup

Install PostgreSQL, then create a database and user:

```sql
CREATE USER campusrag WITH PASSWORD 'choose_a_password';
CREATE DATABASE campusrag OWNER campusrag;
CREATE DATABASE campusrag_test OWNER campusrag;
```

Put the main connection in `DATABASE_URL` and the separate test connection in `TEST_DATABASE_URL` in `.env`. Tests never use `DATABASE_URL`. During early development tables are created automatically at startup; if the team adopts Alembic migrations later, this step will change.

### 4. Optional: Tesseract OCR (scanned PDFs only)

- **Windows:** install a Tesseract Windows build, add its folder to `PATH` (or set `TESSERACT_CMD` in `.env`).
- **Ubuntu/Debian:** `sudo apt install tesseract-ocr`
- **macOS:** `brew install tesseract`

### 5. Start the backend (FastAPI)

```bash
cd Backend
uvicorn main:app --reload --port 8000
```
Open `http://localhost:8000/docs` to see the API documentation.

### 6. Frontend setup and start (React)

```bash
cd Frontend
npm install
cp .env.example .env        # Windows: copy .env.example .env
npm run dev
```
Open the URL shown by Vite (normally `http://localhost:5173`).

### 7. Build the knowledge base

Run from `Backend/`, with the virtual environment active:

```bash
# Index one approved PDF from the local data/raw/pdfs/ folder
python -m scripts.build_index --pdf data/raw/pdfs/SY-BTech-Academic-Calendar_26-27-Term-I.pdf --source-url https://www.pvgcoet.ac.in/wp-content/uploads/2026/07/SY-BTech-Academic-Calendar_26-27Term-I.pdf.pdf --document-name "SY BTech Academic Calendar AY 2026-27 Term I" --category academic-calendar
```

Copy an approved PDF into `data/raw/pdfs/` before indexing; web scraping is not part of this prototype. The first run downloads the configured embedding model from Hugging Face. Re-running the command upserts stable chunk IDs instead of duplicating them; rebuilding remains necessary whenever you change the embedding model.

### 8. Ask a question from the index

Run from `Backend/`. Set `GEMINI_API_KEY` and `GEMINI_MODEL` in `Backend/.env` first:

```powershell
python -m scripts.ask_question "What does the calendar say about changes to activity dates?"
```

The demo prints the answer and source page. `MIN_RELEVANCE_SCORE` is optional and left blank by default; the prompt-only "not found" response is used until a larger evaluation set supports threshold tuning.

**Prototype notes:** the current calendar produces 5 chunks with 800-character chunks and 120-character overlap. PDF table extraction places event names and dates in separate text runs, so some event-to-date relationships may be ambiguous. A relevant query and an unrelated weather query also had close similarity scores (about 0.60 and 0.58), so a fixed threshold is not calibrated yet.

> Before scraping, read the college website's `robots.txt` and terms of use, and get permission from the college if required. Use only public, official content.

---

## 16. Environment Variables and Security

### `Backend/.env.example`

```env
# --- Gemini (LLM) ---
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash        # verify current model names in Google AI docs
LLM_TEMPERATURE=0.1

# --- Embeddings (must be identical for indexing and querying) ---
EMBEDDING_PROVIDER=local             # local | gemini
EMBEDDING_MODEL=BAAI/bge-small-en-v1.5

# --- ChromaDB ---
CHROMA_PERSIST_DIR=./chroma_db
CHROMA_COLLECTION=campusrag_chunks

# --- Retrieval / chunking ---
TOP_K=5
MIN_RELEVANCE_SCORE=0.35             # placeholder: tune with the evaluation set
CHUNK_SIZE=800
CHUNK_OVERLAP=120

# --- PostgreSQL ---
DATABASE_URL=postgresql+psycopg://campusrag:CHANGE_ME@localhost:5432/campusrag
TEST_DATABASE_URL=postgresql+psycopg://campusrag:CHANGE_ME@localhost:5432/campusrag_test

# --- API ---
CORS_ORIGINS=http://localhost:5173
ADMIN_API_KEY=                       # for admin endpoints (see open decisions)

# --- Scraper ---
SCRAPER_USER_AGENT=CampusRAG-Student-Project
SCRAPER_DELAY_SECONDS=2
TESSERACT_CMD=                       # optional, Windows path if not in PATH
```

### `Frontend/.env.example`

```env
VITE_API_BASE_URL=http://localhost:8000/api
```

### Security checklist

- [ ] `.env` is in `.gitignore`; only `.env.example` (with empty values) is committed.
- [ ] `chroma_db/`, `data/raw/`, `.venv/`, `node_modules/` are in `.gitignore`.
- [ ] The Gemini key exists **only** in the backend `.env`; never in React code (anything in a `VITE_` variable is public in the browser).
- [ ] Admin endpoints require authentication.
- [ ] Validate upload type and size (PDF only, size limit); store files under generated names.
- [ ] CORS limited to the frontend origin.
- [ ] Do not log full API keys or full user chats unnecessarily.
- [ ] If a key is ever committed by mistake, revoke it immediately and create a new one.
- [ ] Prompt-injection awareness: scraped text is treated as **data**, and the prompt tells the model to ignore instructions found inside context.

---

## 17. Important Architecture Decisions

### Confirmed decisions
- React + Vite + Tailwind frontend, separate from the FastAPI backend (no Streamlit).
- FastAPI + Uvicorn + Pydantic backend; PostgreSQL for application data.
- LangChain for orchestration, Gemini for answer generation, ChromaDB for vectors.
- Ingestion tools: Requests, BeautifulSoup, PyMuPDF, optional Tesseract.
- Three-member split as in [section 5](#5-team-division).

### Recommendations (to be confirmed by the team)
| Decision | Recommendation | Why |
|----------|---------------|-----|
| Embedding model | Start with local `bge-small-en-v1.5`, compare with one more option | Free, no rate limits, easy to explain; configurable |
| Backend style | Modular monolith | Enough for a student project; simpler to run and demo |
| Ingestion trigger | CLI scripts + FastAPI background task for admin uploads | No task queue needed |
| Citation source | Built from chunk metadata, not from LLM text | Prevents fake citations |
| Outdated documents | `is_active` flag instead of deleting | Keeps history, easy to roll back |
| OCR | Only when a page has no extractable text | OCR is slow and less accurate |
| LangChain usage | Use for LLM calls/prompts/retrieval glue; keep the pipeline readable | Avoid hiding logic behind heavy abstractions |

### Open decisions
These are **not decided** and must be settled in Phase 1 (Issue #02/#03):

1. **Which college and which exact sources** (pages, PDFs) form the knowledge base, and whether we have permission to scrape.
2. **Embedding model** final choice (after comparison).
3. **Users and authentication:** are student chats anonymous (browser session ID) or do students log in? How is the admin protected (API key vs. login)?
4. **Faculty interface:** the original idea mentioned faculty users. Is a separate faculty view required, or is one chat for everyone enough?
5. **Languages:** are documents English only, or also Hindi/Marathi?
6. **Page convention** for web pages in metadata (`0`, `-1` or empty).
7. **Gemini model and quota** to use for development vs. final demo.

### Constraints to remember
- Same embedding model for documents and queries; changing it means a full re-index (the model name is stored in metadata to detect mismatch).
- ChromaDB metadata supports only simple scalar types.
- Scanned PDFs and tables may extract badly; check extraction output by eye.
- Not every web page may be scrapeable; respect `robots.txt` and rate limits.
- Gemini free-tier limits can affect evaluation runs and demos; plan for this.
- Hallucination is reduced, not eliminated.

---

## 18. Resources

- [FastAPI](https://fastapi.tiangolo.com/)
- [Pydantic](https://docs.pydantic.dev/)
- [React](https://react.dev/)
- [Vite](https://vitejs.dev/)
- [Tailwind CSS](https://tailwindcss.com/docs)
- [React Router](https://reactrouter.com/)
- [LangChain (Python)](https://python.langchain.com/)
- [Google Gemini API / AI Studio](https://ai.google.dev/)
- [ChromaDB](https://docs.trychroma.com/)
- [Sentence Transformers](https://www.sbert.net/)
- [PyMuPDF](https://pymupdf.readthedocs.io/)
- [Beautiful Soup](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [Tesseract OCR](https://tesseract-ocr.github.io/)
- [SQLAlchemy](https://docs.sqlalchemy.org/)
- [PostgreSQL](https://www.postgresql.org/docs/)
- [pytest](https://docs.pytest.org/)

---

## 19. Project Status

**Current phase: Prototype (Issues #04–#05).**

| Area | Status |
|------|--------|
| Requirements and architecture | Drafted (this document) |
| Repository and folder structure | Not created |
| Interface contracts | Not finalised |
| Prototype | Not started |
| Ingestion pipeline | Not started |
| RAG pipeline | Prototype implemented; live Gemini call awaits API configuration |
| Backend API | Not started |
| Frontend | Not started |
| Evaluation | Not started |

No features are implemented, no evaluation results exist, and there is no deployment. Update this table as issues are completed.

---

## 20. License

This is an academic final-year project. **No open-source license has been selected yet.** Until the team and the college decide on one, all rights are reserved by the authors and use is limited to educational evaluation. Add a `LICENSE` file once a license is chosen.

Team members: `<Member 1>`, `<Member 2>`, `<Member 3>` — Department of Computer Engineering, `<College Name>`, `<Academic Year>`. Guide: `<Guide Name>`.
