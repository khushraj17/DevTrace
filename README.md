# DevTrace

**AI-powered codebase intelligence for understanding and exploring
GitHub repositories.**

DevTrace ingests a GitHub repository, parses source files into
structured code chunks, generates code embeddings, and stores them in
PostgreSQL with pgvector. You can then ask questions about an indexed
repository and receive answers grounded in retrieved code with source
citations.

## Live Demo

-   **Frontend:** https://devtrace-ebon.vercel.app/
-   **Backend API:** https://devtrace-5eto.onrender.com
-   **API documentation:** https://devtrace-5eto.onrender.com/docs
-   **Health check:** https://devtrace-5eto.onrender.com/health

## Features

-   **GitHub repository ingestion** --- clone and index GitHub
    repositories.
-   **Code-aware parsing and chunking** --- process source files into
    structured chunks using Tree-sitter-based parsing and dedicated
    chunking services.
-   **Code embeddings** --- generate embeddings with Jina AI's code
    embedding API.
-   **Vector search** --- store and retrieve code embeddings using
    PostgreSQL and pgvector.
-   **RAG-powered chat** --- ask natural-language questions about an
    indexed repository.
-   **Source citations** --- responses include source file paths,
    qualified names, and line ranges where available.
-   **Repository status tracking** --- track ingestion states such as
    processing, completed, and failed.

## Architecture


```mermaid

flowchart TD
    USER([User])

    subgraph FRONTEND["Frontend — React + Vite | Vercel"]
        UI["DevTrace Web Interface"]
        REPO_INPUT["Enter GitHub Repository URL"]
        CHAT_INPUT["Ask Questions About Codebase"]
        DISPLAY["Display Answers + Source Citations"]
    end

    subgraph BACKEND["Backend — FastAPI | Render"]
        API["FastAPI REST API"]
        INGEST_API["POST /repositories/ingest"]
        CHAT_API["POST /repositories/{id}/chat"]

        subgraph INGESTION["Repository Ingestion Pipeline"]
            VALIDATE["Validate GitHub URL"]
            CLONE["Clone Repository"]
            FILE_SCAN["Scan Supported Source Files"]
            PARSE["Tree-sitter Code Parser"]
            ELEMENTS["Extract Code Elements<br/>Classes, Functions, Methods"]
            CHUNK["Code Chunker"]
            CONTEXT["Attach Parent and File Context"]
            EMBED_TEXT["Prepare Embedding Text"]
            EMBEDDING["Generate Code Embeddings"]
            SAVE_CHUNKS["Save Repository and Code Chunks"]
        end

        subgraph RAG["Repository Chat — RAG Pipeline"]
            QUESTION["Receive User Question"]
            QUERY_EMBED["Generate Query Embedding"]
            RETRIEVE["Retrieve Relevant Code Chunks"]
            VECTOR["Vector Similarity Search"]
            KEYWORD["Keyword Search"]
            FUSION["Combine Results — RRF"]
            CONTEXT_BUILD["Build Context with Source References"]
            PROMPT["Construct LLM Prompt"]
            GENERATE["Generate Answer"]
            CHECK["Check Evidence Sufficiency"]
            RESPONSE["Prepare Answer + Citations"]
        end
    end

    subgraph DATABASE["Database — Supabase PostgreSQL + pgvector"]
        REPOS[("Repositories Table")]
        CHUNKS[("Code Chunks Table")]
        VECTORS[("Vector Embeddings")]
    end

    subgraph EXTERNAL["External AI Services"]
        JINA["Jina AI<br/>Code and Query Embeddings"]
        GROQ["Groq API<br/>LLM — gpt-oss-120b"]
    end

    USER --> UI
    UI --> REPO_INPUT
    UI --> CHAT_INPUT

    REPO_INPUT --> INGEST_API
    CHAT_INPUT --> CHAT_API

    INGEST_API --> VALIDATE
    VALIDATE --> CLONE
    CLONE --> FILE_SCAN
    FILE_SCAN --> PARSE
    PARSE --> ELEMENTS
    ELEMENTS --> CHUNK
    CHUNK --> CONTEXT
    CONTEXT --> EMBED_TEXT
    EMBED_TEXT --> EMBEDDING
    EMBEDDING --> JINA
    JINA --> SAVE_CHUNKS

    SAVE_CHUNKS --> REPOS
    SAVE_CHUNKS --> CHUNKS
    SAVE_CHUNKS --> VECTORS

    CHAT_API --> QUESTION
    QUESTION --> QUERY_EMBED
    QUERY_EMBED --> JINA
    JINA --> RETRIEVE

    RETRIEVE --> VECTOR
    RETRIEVE --> KEYWORD
    VECTOR <--> VECTORS
    KEYWORD <--> CHUNKS

    VECTOR --> FUSION
    KEYWORD --> FUSION
    FUSION --> CONTEXT_BUILD
    CONTEXT_BUILD --> PROMPT
    PROMPT --> GROQ
    GROQ --> GENERATE
    GENERATE --> CHECK
    CHECK --> RESPONSE
    RESPONSE --> DISPLAY
    DISPLAY --> UI

    REPOS -.-> CHAT_API

    classDef frontend fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef backend fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef database fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef external fill:#f3e8ff,stroke:#9333ea,color:#581c87

    class UI,REPO_INPUT,CHAT_INPUT,DISPLAY frontend
    class API,INGEST_API,CHAT_API,VALIDATE,CLONE,FILE_SCAN,PARSE,ELEMENTS,CHUNK,CONTEXT,EMBED_TEXT,EMBEDDING,SAVE_CHUNKS,QUESTION,QUERY_EMBED,RETRIEVE,VECTOR,KEYWORD,FUSION,CONTEXT_BUILD,PROMPT,GENERATE,CHECK,RESPONSE backend
    class REPOS,CHUNKS,VECTORS database
    class JINA,GROQ external

```

## Tech Stack

  Layer              Technologies
  ------------------ --------------------------------------------
  Frontend           React, Vite, React Router, React Markdown
  Backend            Python, FastAPI, SQLAlchemy, Pydantic
  Parsing            Tree-sitter Language Pack
  Embeddings         Jina AI --- `jina-embeddings-v2-base-code`
  Vector database    PostgreSQL, pgvector
  LLM integration    Groq, LangChain Groq
  Frontend hosting   Vercel
  Backend hosting    Render
  Database hosting   Supabase

## How It Works

### 1. Repository ingestion

1.  The frontend sends a GitHub repository URL to the backend.
2.  The backend validates the URL and checks whether the repository is
    already indexed or being processed.
3.  The repository is cloned.
4.  Source files are scanned and parsed.
5.  The chunking pipeline creates structured chunks.
6.  Jina AI generates embeddings for the chunks.
7.  Chunks and vectors are stored in PostgreSQL with pgvector.
8.  The repository status is updated.

### 2. Ask questions about a repository

1.  The frontend sends a question with the repository ID.
2.  The backend retrieves relevant code context from the indexed
    repository.
3.  The RAG pipeline passes the retrieved context to the LLM.
4.  The LLM generates an answer based on the retrieved context.
5.  The API returns the answer, citations, evidence status, and model
    usage information.

```mermaid
flowchart TD
    USER([User])

    subgraph FRONTEND["Frontend — React + Vite"]
        UI["DevTrace Interface"]
        REPO["Submit GitHub Repository URL"]
        ASK["Ask Question About Repository"]
        RESULT["Display Answer, Citations and Evidence Status"]
    end

    subgraph BACKEND["Backend — FastAPI"]
        API["REST API"]

        subgraph INGESTION["1. Repository Ingestion"]
            VALIDATE["Validate GitHub URL"]
            CHECK{"Already Indexed<br/>or Processing?"}
            CLONE["Clone Repository"]
            SCAN["Scan and Parse Source Files"]
            CHUNK["Create Structured Code Chunks"]
            EMBED["Generate Embeddings"]
            STORE["Store Chunks and Vectors"]
            STATUS["Update Repository Status"]
        end

        subgraph QUESTION["2. Repository Question Answering"]
            RECEIVE["Receive Question and Repository ID"]
            RETRIEVE["Retrieve Relevant Code Context"]
            RAG["Build RAG Context"]
            LLM["Generate Answer Using LLM"]
            RESPONSE["Prepare API Response"]
        end
    end

    subgraph SERVICES["External Services"]
        JINA["Jina AI — Embeddings"]
        GROQ["Groq — LLM"]
    end

    subgraph DATABASE["Supabase — PostgreSQL + pgvector"]
        REPOS[("Repositories")]
        CHUNKS[("Code Chunks")]
        VECTORS[("Embeddings")]
    end

    USER --> UI
    UI --> REPO
    UI --> ASK

    REPO --> API
    API --> VALIDATE
    VALIDATE --> CHECK

    CHECK -->|No| CLONE
    CHECK -->|Yes| STATUS
    CLONE --> SCAN
    SCAN --> CHUNK
    CHUNK --> EMBED
    EMBED --> JINA
    JINA --> STORE
    STORE --> REPOS
    STORE --> CHUNKS
    STORE --> VECTORS
    STORE --> STATUS

    ASK --> RECEIVE
    RECEIVE --> RETRIEVE
    RETRIEVE --> CHUNKS
    RETRIEVE --> VECTORS
    RETRIEVE --> RAG
    RAG --> LLM
    LLM --> GROQ
    GROQ --> RESPONSE
    RESPONSE --> RESULT
    RESULT --> UI

    classDef frontend fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef backend fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef database fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef external fill:#f3e8ff,stroke:#9333ea,color:#581c87

    class UI,REPO,ASK,RESULT frontend
    class API,VALIDATE,CHECK,CLONE,SCAN,CHUNK,EMBED,STORE,STATUS,RECEIVE,RETRIEVE,RAG,LLM,RESPONSE backend
    class REPOS,CHUNKS,VECTORS database
    class JINA,GROQ external
```


<br>
<br>

# API Endpoints

The API uses the `/api/v1` prefix.

  ---------------------------------------------------------------------------------------------
  Method                  Endpoint                                      Description
  ----------------------- --------------------------------------------- -----------------------
  GET                     `/health`                                     Check backend health

  POST                    `/api/v1/repositories/ingest`                 Ingest a GitHub
                                                                        repository

  GET                     `/api/v1/repositories`                        List indexed
                                                                        repositories

  GET                     `/api/v1/repositories/{repository_id}`        Get repository details

  DELETE                  `/api/v1/repositories/{repository_id}`        Delete a repository
                                                                        record

  POST                    `/api/v1/repositories/{repository_id}/chat`   Ask a question about a
                                                                        repository
  ---------------------------------------------------------------------------------------------

### Ingest a repository

`POST /api/v1/repositories/ingest`

Request:

``` json
{
  "github_url": "https://github.com/owner/repository"
}
```

### Chat with a repository

`POST /api/v1/repositories/{repository_id}/chat`

Request:

``` json
{
  "message": "Explain how authentication works in this project."
}
```

The chat response includes an `answer`, a `citations` array, an
`insufficient_evidence` flag, and optional model usage information.

For complete request and response schemas, use the Swagger documentation
at `/docs`.

## Deployment

The current deployment uses:

-   **Frontend:** Vercel, with the project root set to `frontend`.
-   **Backend:** Render, with the project root set to `backend`.
-   **Database:** Supabase PostgreSQL with pgvector.

Configure these environment variables in the respective hosting
dashboards.

**Render backend** - `DATABASE_URL` - `JINA_API_KEY` - `GROQ_API_KEY` -
`GROQ_MODEL` (optional; the backend has a default)

**Vercel frontend** -
`VITE_API_BASE_URL=https://devtrace-5eto.onrender.com/api/v1`

The backend CORS configuration must include the deployed frontend
origin. After changing frontend environment variables in Vercel,
redeploy the frontend so the new build receives them.

## Production Smoke Tests

The deployed application has been smoke-tested with these results:

-   Backend health endpoint returned a healthy status.
-   Render successfully queried the Supabase repository table.
-   A GitHub repository was ingested successfully, with **404 chunks
    saved** in the tested run.
-   RAG chat returned answers with source citations for tested
    questions.

These are initial smoke tests, not a guarantee of accuracy for every
repository or question.

## Project Structure

DevTrace follows a modular architecture with separate frontend and backend applications.

### Backend — FastAPI

| Module | Responsibility |
|---|---|
| `api/` | REST API endpoints and route handling |
| `core/` | Application configuration and settings |
| `db/` | Database connection and initialization |
| `models/` | SQLAlchemy database models |
| `schemas/` | Pydantic request and response schemas |
| `services/chunking/` | Splitting source code into structured chunks |
| `services/embeddings/` | Generating code embeddings using Jina AI |
| `services/ingestion/` | GitHub repository ingestion pipeline |
| `services/llm/` | LLM integration using Groq |
| `services/parsing/` | Parsing source code using Tree-sitter |
| `services/rag/` | Retrieval-augmented question answering |
| `services/retrieval/` | Relevant code retrieval and ranking |

### Frontend — React + Vite

| Module | Responsibility |
|---|---|
| `components/` | Reusable UI components |
| `pages/` | Application pages and views |
| `services/` | Backend API communication |
| `styles/` | Application styling and themes |

### High-level organization

```mermaid
flowchart TD
    A["DevTrace"] --> B["Backend — FastAPI"]
    A --> C["Frontend — React + Vite"]

    B --> D["API Layer"]
    B --> E["Core & Database"]
    B --> F["Service Layer"]

    F --> G["Ingestion"]
    F --> H["Parsing"]
    F --> I["Chunking"]
    F --> J["Embeddings"]
    F --> K["Retrieval"]
    F --> L["RAG & LLM"]

    C --> M["Components"]
    C --> N["Pages"]
    C --> O["API Services"]
    C --> P["Styles"]
```

<br>


## Limitations and Future Improvements

DevTrace is an evolving project. Current production smoke tests cover
the main ingestion and question-answering paths, but broader evaluation
is still needed.

Potential next improvements:

-   More comprehensive retrieval and answer-quality evaluation.
-   Better citation line-number validation.
-   Re-indexing when a repository's commit changes.
-   Authentication, authorization, and per-user repository isolation.
-   Background jobs and progress reporting for large repositories.
-   Automated database migrations.

## Contributing

Contributions, bug reports, and suggestions are welcome. For significant
changes, open an issue first to discuss the proposed change.

## License

No license has been specified yet. Until a license is added to this
repository, assume that standard copyright restrictions apply.
