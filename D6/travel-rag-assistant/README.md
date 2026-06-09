# 🚀 D6 Travel RAG Assistant (Caching + Observability)

## 📖 Overview
This Day 6 project is an advanced RAG-based travel assistant that combines retrieval, layered caching, and observability. It serves contextual travel answers through FastAPI, using fingerprint cache, semantic cache, and a RAG pipeline with monitoring hooks.

## ✅ Key Features
- RAG endpoint with retrieval + generation workflow
- Two cache layers: exact fingerprint cache and semantic similarity cache
- Response metadata includes cache source, trace ID, and retrieved context
- Prometheus metrics endpoint for operational visibility
- Langfuse tracing integration hooks
- Data collection/indexing scripts + assignment notebook (`D6_Assignment.ipynb`)

## 🧰 Tech Stack
- Python
- FastAPI + Uvicorn
- LangChain + LangGraph
- Qdrant (vector store)
- Redis (caching)
- Sentence Transformers (embeddings)
- Langfuse + Prometheus (observability)
- Jupyter Notebook (`D6_Assignment.ipynb`)

## ⚙️ Setup Instructions
1. Open project folder:
   ```bash
   cd D6/travel-rag-assistant
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create `.env` with required settings:
   ```env
   GOOGLE_API_KEY=your_google_api_key
   API_HOST=0.0.0.0
   API_PORT=8001
   REDIS_HOST=localhost
   REDIS_PORT=6379
   QDRANT_HOST=localhost
   QDRANT_PORT=6333
   LANGFUSE_PUBLIC_KEY=your_langfuse_public_key
   LANGFUSE_SECRET_KEY=your_langfuse_secret_key
   ```
4. Ensure dependent services are running (Redis + Qdrant).

## ▶️ Running the Application
```bash
python main.py
```

## 📡 API Endpoints
- `POST /rag-travel-assistant` - main query endpoint
- `GET /health` - service health status
- `GET /metrics` - Prometheus metrics output

Example request:
```json
{
  "query": "I want to visit Tokyo in spring and need budget itinerary ideas"
}
```

Example response shape:
```json
{
  "response": "...",
  "source": "rag",
  "metadata": {
    "fingerprint_hit": false,
    "cache_hit": false,
    "trace_id": "...",
    "memories_retrieved": [],
    "retrieved_context": ["..."]
  }
}
```

## 🧪 Testing
Run API tests:
```bash
python test_api.py
```

Optional helper scripts:
```bash
python scripts/test_search.py
python scripts/test_cache.py
python clear_cache.py
```

## 🗂️ Project Structure
```text
travel-rag-assistant/
├── D6_Assignment.ipynb
├── main.py
├── models.py
├── config.py
├── rag/
├── cache/
├── monitoring/
├── data_collection/
├── scripts/
├── documents/
├── requirements.txt
├── test_api.py
└── README.md
```

## 🛠️ Troubleshooting
- **`400 Query cannot be empty`:** send non-empty `query`
- **Redis/Qdrant connection errors:** verify service hosts/ports and availability
- **No cache hits observed:** run repeated/similar queries and inspect response `source`
- **Metrics/tracing missing:** verify Prometheus/Langfuse configuration variables

## 📄 License / Attribution
Educational assignment project for internship learning.
