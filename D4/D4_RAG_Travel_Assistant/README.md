# RAG-Enhanced Travel Assistant (Day 4 Assignment)

A Retrieval-Augmented Generation (RAG) travel assistant that combines semantic retrieval with LLM generation to answer travel questions. Built components:

- Qdrant (in-memory) vector store for document embeddings
- Hybrid search (semantic + keyword boosting)
- Gemini 2.5 Flash (LLM) for grounded response generation
- LangGraph for workflow/state orchestration
- FastAPI for a simple REST interface

---

## 🎯 Project Overview

This repository implements a small RAG pipeline tailored for travel-related queries. Given a user query the service:

- retrieves relevant documents from a Qdrant vector collection using a hybrid scoring function
- formats the retrieved context
- calls a generation model (Gemini) to produce a grounded answer
- returns the answer together with the source metadata used

---

## 📋 Features

- Hybrid retrieval: semantic embeddings (sentence-transformers) + keyword boosting
- Metadata filters: restrict retrieval by `country` and `category`
- Simple RAG pipeline implemented in `src/rag_pipeline.py`
- LangGraph integration to model the retrieve→format→generate workflow
- FastAPI endpoint for easy querying and interactive documentation

---

## 🧰 Tech Stack

- Python + FastAPI
- LangChain + LangGraph
- Google Gemini 2.5 Flash
- Qdrant vector database
- Sentence-transformers embeddings
- Jupyter Notebook (`D4_assignment.ipynb`)

---

## 🏗️ Project Structure

Top-level layout:

```
D4_RAG_Travel_Assistant/
├─ D4_assignment.ipynb
├─ generate_travel_dataset.py
├─ main.py
├─ README.md
├─ requirements.txt
├─ test_api.py
├─ travel_data.py
├─ d4_output.txt
├─ data/
│  └─ travel_documents.json
└─ src/
   ├─ __init__.py
   ├─ api.py
   ├─ embeddings.py
   ├─ graph.py
   ├─ qdrant_setup.py
   ├─ rag_pipeline.py
   └─ retriever.py
```

Key code locations:

- API server: [src/api.py](src/api.py)
- RAG orchestration: [src/rag_pipeline.py](src/rag_pipeline.py)
- Retriever & hybrid search: [src/retriever.py](src/retriever.py)
- Embeddings: [src/embeddings.py](src/embeddings.py)
- Qdrant helper: [src/qdrant_setup.py](src/qdrant_setup.py)

---

## Installation

1. Create and activate a Python virtual environment (recommended):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. (Optional) Recreate the vector dataset from source documents:

```bash
python generate_travel_dataset.py
```

---

## Configuration

Environment variables used by the project (examples):

- `GEMINI_API_KEY` — API key for Gemini model (if using remote LLM)
- `QDRANT_HOST` / `QDRANT_PORT` — optional Qdrant connection settings (defaults to in-memory/local)

Set these in your shell or CI environment before running the server.

---

## Running the API

Start the app (the repository includes a simple `main.py` launcher):

```bash
python main.py
```

Alternatively (if you prefer uvicorn and `src.api:app`):

```bash
uvicorn src.api:app --reload --port 8000
```

Open the interactive docs at `http://127.0.0.1:8000/docs` after starting the server.

---

## API Endpoints

- `POST /rag-travel` — main RAG query endpoint
  - Request JSON: `{ "query": "string", "country": "string?", "category": "string?", "top_k": int? }`
  - Response JSON: `{ "answer": "string", "retrieved_context": [...], "debug": {...} }`

- `GET /health` — simple health check

See [src/api.py](src/api.py) for request/response schemas and implementation details.

---

## Testing

Run the included lightweight test script:

```bash
python test_api.py
```

This script exercises the API endpoints and verifies basic behavior.

---

## Troubleshooting & Notes

- If embeddings or the Qdrant collection are missing, run `generate_travel_dataset.py` to (re)create them.
- For local development the project defaults to an in-memory Qdrant instance; adjust `src/qdrant_setup.py` to persist data.
- The hybrid scoring weights (α) and `top_k` are configurable where retrieval is invoked in `src/retriever.py`.

---

## Credits

Built as a Day 4 assignment demonstrating a compact RAG pipeline using open-source components and the Gemini model for generation.

---

## License

This project is provided for educational purposes. See repository owner for licensing preferences.
