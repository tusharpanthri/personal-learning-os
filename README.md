# Personal Learning OS

A full-stack RAG (Retrieval-Augmented Generation) learning tool: ingest your own notes,
PDFs, or articles, ask questions about them in a streaming chat UI with citations back to
the exact source chunks, and generate summaries/quizzes from the material. Built to run
entirely on free tiers / local infra.

## Architecture

```
┌─────────────────────────┐        ┌──────────────────────────┐        ┌─────────────────────┐
│   Next.js 14 (App Router)│  HTTP  │       FastAPI backend    │        │   PostgreSQL +      │
│                          │───────▶│                          │───────▶│   pgvector           │
│  /library  /chat  /study │◀───────│  documents / query /     │◀───────│  (Docker, local)     │
│  streaming fetch (NDJSON)│  NDJSON│  study-aids routers      │  SQL   │  documents, chunks,  │
└─────────────────────────┘ stream  └───────────┬──────────────┘        │  chat_*, study_aids   │
                                                 │                       └─────────────────────┘
                              ┌──────────────────┼──────────────────┐
                              ▼                                     ▼
                    ┌───────────────────┐                ┌────────────────────┐
                    │ Embeddings         │                │ LLM generation      │
                    │ Cohere (hosted,    │                │ Groq (hosted,       │
                    │ free trial key)    │                │ free tier, fast)    │
                    │  — swap to Ollama  │                │  — swap to Ollama   │
                    │  (local) via env   │                │  (local) via env    │
                    └───────────────────┘                └────────────────────┘
```

**Ingestion flow:** upload/paste → FastAPI chunks text (LangChain `RecursiveCharacterTextSplitter`)
→ embeds each chunk (Cohere or Ollama) → stores chunk + vector + metadata in `pgvector`.

**Query flow:** question → embed query → cosine-similarity search in `pgvector` (top-k) →
build a grounded prompt from the retrieved chunks (LangChain messages) → stream the answer
token-by-token from Groq (or Ollama) to the browser as newline-delimited JSON → persist the
turn to Postgres. Every answer is required (by prompt) to cite the numbered excerpt it used;
the UI renders those citations with the source document, chunk snippet, and similarity score.

**Study aids:** given a document, concatenate its chunks and ask the LLM for a JSON summary
and/or a JSON quiz, stored in `study_aids` and re-fetchable without regenerating.

## What's hosted vs. local — read this before you rely on it

| Component | Where it runs | Free tier? | What breaks if it's rate-limited |
|---|---|---|---|
| Next.js frontend | Local (`npm run dev`) | N/A, no cost | — |
| FastAPI backend | Local / Docker | N/A, no cost | — |
| PostgreSQL + pgvector | Local / Docker | N/A, no cost, no rate limits | — |
| **Embeddings** | **Cohere API (hosted)** | Free trial key, rate-limited (roughly 100 calls/min, monthly cap on a trial key — check your dashboard, Cohere changes trial limits over time) | Ingestion and query embedding calls start failing with 429s. Documents will sit in `processing` and flip to `failed` with the error surfaced in the Library UI. |
| **LLM generation** | **Groq API (hosted)** | Free tier, rate-limited per-model (requests/min and tokens/min quotas that vary by model — check `console.groq.com`) | `/query` streams an `error` event mid-answer instead of finishing; study-aid generation returns a 502 with the provider error message. |

Both hosted dependencies are abstracted behind LangChain's standard interfaces
(`Embeddings` for Cohere, `BaseChatModel` for Groq), so nothing in the ingestion/query/study
code branches on provider — only `backend/app/embeddings/factory.py` and
`backend/app/llm/factory.py` know which one is active.

### Swapping providers (e.g. when you hit a rate limit)

1. Install and run [Ollama](https://ollama.com) locally, then pull the models:
   ```
   ollama pull nomic-embed-text
   ollama pull llama3.1
   ```
2. In `.env`, set:
   ```
   EMBEDDING_PROVIDER=ollama
   LLM_PROVIDER=ollama
   EMBEDDING_DIM=768   # nomic-embed-text's output dimension (Cohere's is 1024)
   ```
3. **Important:** the `chunks.embedding` column is a fixed-width `vector(N)` in Postgres.
   Changing `EMBEDDING_DIM` after documents already exist means old vectors and new vectors
   are different dimensions and not comparable — you must delete and re-ingest existing
   documents after switching embedding providers. `LLM_PROVIDER` can be swapped freely at
   any time with no re-ingestion needed (it only affects generation, not storage).

## Running it

Prerequisites: Docker, Node 18+, and free API keys from
[Cohere](https://dashboard.cohere.com/api-keys) and [Groq](https://console.groq.com/keys)
(or Ollama installed locally if you're using the local fallback from the start).

```bash
# 1. Configure environment
cp .env.example .env
# edit .env and add COHERE_API_KEY / GROQ_API_KEY

# 2. Start Postgres+pgvector and the FastAPI backend
docker compose up --build
# backend now on http://localhost:8010 (health check: GET /health)

# 3. Run the frontend
cd frontend
cp .env.example .env.local   # NEXT_PUBLIC_API_BASE_URL=http://localhost:8010
npm install
npm run dev
# frontend now on http://localhost:3000
```

Open http://localhost:3000 — it redirects to the Library. Ingest a document, wait for its
status to flip from `processing` to `ready` (polls automatically), then use Chat or Study
Aids.

## Project structure

```
backend/
  app/
    main.py              FastAPI app, CORS, router wiring, startup table creation
    config.py             pydantic-settings — all env vars in one place
    db.py                 SQLAlchemy engine/session
    models.py              Document, Chunk, ChatSession, ChatMessage, StudyAid
    schemas.py             Pydantic request/response models
    ingestion.py           text extraction (pdf/txt), chunking, embed+store
    embeddings/factory.py  Cohere | Ollama embeddings behind langchain Embeddings interface
    llm/factory.py         Groq | Ollama chat model behind langchain BaseChatModel interface
    rag/
      retrieval.py         pgvector cosine-similarity search
      chain.py             prompt construction with numbered, cited context
      study.py             summary/quiz JSON prompts + parsing
    routers/
      documents.py         upload / paste / list / delete
      query.py              streaming NDJSON chat endpoint + session history
      study.py               study-aid generation + retrieval
db/
  init.sql                 CREATE EXTENSION vector (runs on first Postgres init)
frontend/
  app/
    library/page.tsx        upload/paste + document list, polls processing status
    chat/page.tsx            streaming chat, citation display, document scoping
    study/page.tsx            summary/quiz generation + interactive quiz UI
  lib/api.ts                 typed fetch client incl. NDJSON stream reader
docker-compose.yml           postgres/pgvector + backend (frontend runs via npm)
```

## Notes on the streaming protocol

`/query` returns `application/x-ndjson` (one JSON object per line) rather than SSE, so a
plain `fetch` + `ReadableStream` reader on the frontend is enough — no `EventSource`
polyfills needed. Event sequence: `session` (id, in case one didn't exist yet) →
`citations` (retrieved chunks, sent before generation starts so the UI can show sources
immediately) → repeated `token` events → `done` (persisted message id) or `error`.
