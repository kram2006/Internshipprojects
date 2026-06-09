# Memory Travel Assistant API

## 📖 Overview
A sophisticated travel assistant API built with FastAPI, featuring persistent memory (Mem0), intelligent caching (RedisSemanticCache), request fingerprinting, and LangGraph workflow orchestration.

## 🎯 Features

- **Mem0 Memory Integration**: Stores and retrieves user preferences and conversation history
- **RedisSemanticCache**: Caches similar queries to reduce LLM calls and improve response time
- **Request Fingerprinting**: Detects exact duplicate queries using SHA256 hashing
- **LangGraph Workflow**: Orchestrates memory retrieval, caching, and LLM generation
- **Gemini Flash LLM**: Fast, efficient AI-powered travel recommendations

## 🧰 Tech Stack

- Python + FastAPI
- LangGraph + LangChain Google GenAI
- Mem0 + Qdrant (memory layer)
- Redis semantic cache
- Pydantic + python-dotenv
- Jupyter Notebook (`D5_assignment.ipynb`)

## 🏗️ Architecture

```
User Query → FastAPI Endpoint
    ↓
Check Fingerprint (Exact Match)
    ↓ (if miss)
Retrieve Memories from Mem0
    ↓
Check Semantic Cache
    ↓ (if miss)
Generate Response with Gemini Flash
    ↓
Store in Cache & Memory
    ↓
Return Response
```

## 📋 Prerequisites

1. **Redis Server** (for semantic caching)
   - Install: [https://redis.io/download](https://redis.io/download)
   - Start: `redis-server`
   - Default port: 6379

2. **Qdrant Vector Database** (for Mem0 memory storage)
   - Using Docker: `docker run -p 6333:6333 qdrant/qdrant`
   - Or install locally: [https://qdrant.tech/documentation/quick-start/](https://qdrant.tech/documentation/quick-start/)
   - Default port: 6333

3. **API Keys**
   - Google Gemini API: [https://aistudio.google.com/apikey](https://aistudio.google.com/apikey)
   - OpenAI API: [https://platform.openai.com/api-keys](https://platform.openai.com/api-keys)
   - Mem0 API: [https://app.mem0.ai/](https://app.mem0.ai/)

## 🚀 Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your API keys:

```bash
cp .env.example .env
```

Edit `.env` with your actual API keys:
```
API_PORT=8001
GOOGLE_API_KEY=your_google_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
MEM0_API_KEY=your_mem0_api_key_here
REDIS_HOST=localhost
REDIS_PORT=6379
QDRANT_HOST=localhost
QDRANT_PORT=6333
```

### 3. Start Required Services

**Terminal 1 - Redis:**
```bash
redis-server
```

**Terminal 2 - Qdrant (if using Docker):**
```bash
docker run -p 6333:6333 qdrant/qdrant
```

### 4. Run the API

**Terminal 3:**
```bash
python main.py
```

The API will start on `http://localhost:8001`

## 📡 API Endpoint

### POST `/memory-travel-assistant`

**Request:**
```json
{
  "query": "I want to visit Tokyo in spring to see cherry blossoms"
}
```

**Response:**
```json
{
  "response": "Tokyo in spring is beautiful! Cherry blossoms typically bloom...",
  "source": "llm",
  "metadata": {
    "fingerprint_hit": false,
    "cache_hit": false,
    "memories_retrieved": []
  }
}
```

**Response Sources:**
- `llm`: Fresh response from Gemini Flash
- `exact_fingerprint`: Exact duplicate query (fingerprint cache hit)
- `semantic_cache`: Similar query found in semantic cache
- `error`: Error occurred during processing

## 🧪 Testing

Run the provided test script:

```bash
python test_api.py
```

This will run 6 tests validating:
1. First query handling
2. Follow-up queries with memory context
3. New topic queries
4. Exact duplicate detection (fingerprint)
5. Similar query detection (semantic cache)
6. Error handling (empty queries)

**Expected output:** `Score: 100.0% - ALL TESTS PASSED!`

Detailed logs are saved to `output.txt`.

## 🎨 Design Decisions

### Why LangGraph?
LangGraph provides a clear, maintainable workflow structure with:
- Explicit state management
- Conditional routing (skip LLM if fingerprint hits)
- Easy debugging and visualization
- Modular node design

### Caching Strategy
**Two-tier caching:**
1. **Fingerprint Cache** (exact matches): Instant response for identical queries
2. **Semantic Cache** (similar queries): Reduces LLM calls for semantically similar questions

### Memory Management
Mem0 with Qdrant vector store enables:
- Semantic search over conversation history
- Persistent user preferences across sessions
- Contextual responses based on past interactions

### LLM Choice
Gemini Flash chosen for:
- Fast response times
- Cost-effectiveness
- Good quality for travel recommendations

## 📁 Project Structure

```
D5_assignment/
├── main.py                 # FastAPI application with all components
├── test_api.py            # Test script (provided)
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (not in repo)
├── .env.example          # Environment template
├── README.md             # This file
└── output.txt            # Test logs (generated)
```

## 🔧 Troubleshooting

**Redis Connection Error:**
- Ensure Redis is running: `redis-cli ping` should return `PONG`
- Check port 6379 is not in use

**Qdrant Connection Error:**
- Verify Qdrant is running: `curl http://localhost:6333`
- Check Docker container status if using Docker

**API Key Errors:**
- Verify all API keys in `.env` are valid
- Check for trailing spaces or quotes in `.env` file

**Port Already in Use:**
- Change `API_PORT` in `.env` to a different port (e.g., 8002)
- Update test script accordingly

## 📝 Assignment Compliance

This implementation fulfills all D5 assignment requirements:

✅ **Task 1**: Setup & Imports - All dependencies configured  
✅ **Task 2**: Mem0 Memory - Integrated with Qdrant vector store  
✅ **Task 3**: RedisSemanticCache - Configured with embeddings  
✅ **Task 4**: Request Fingerprinting - SHA256 hash-based detection  
✅ **Task 5**: LangGraph Integration - Complete workflow with all components  
✅ **Task 6**: FastAPI Endpoint - Conforms to OpenAPI specification  

## 📄 License

This is an educational project for GenAI assignment purposes.
