# 🔒 API SAFETY GUIDE - Zero Billing Protection

## ⚠️ IMPORTANT: API Execution Disabled for GitHub Upload

**All main.py files have API initialization disabled by default to prevent accidental API calls and billing.**

---

## 🛑 What's Disabled

1. **Google Gemini API** - No API calls will execute
2. **Redis/Database Connections** - Cache operations skipped
3. **Qdrant Vector DB** - Retrieval disabled
4. **Mem0 Memory Service** - Memory operations disabled
5. **Monitoring/Tracing** - Langfuse tracing disabled
6. **HTTP Server Startup** - uvicorn server won't start automatically

---

## ✅ What's Preserved

- ✅ All source code intact
- ✅ Configuration structure preserved
- ✅ Jupyter notebooks with examples
- ✅ Documentation and README files
- ✅ Requirements.txt for dependency tracking
- ✅ Test files for understanding code flow

---

## 🚀 To Re-Enable APIs (For Safe Local Development)

### Step 1: Create `.env` file with REAL API Keys

```bash
# D1, D2, D3 - Google Gemini
GOOGLE_API_KEY=your_real_api_key_here
API_PORT=8001

# D5 - Add Memory Service
MEM0_API_KEY=your_mem0_key_here
REDIS_HOST=localhost
REDIS_PORT=6379

# D6 - RAG Components
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=your_qdrant_key_here

# D7 - Guardrails
PRESIDIO_API_KEY=your_presidio_key_here
```

### Step 2: Enable API in Each main.py

Find this line in each `main.py`:
```python
# ⛔ API EXECUTION DISABLED FOR GITHUB UPLOAD (ZERO BILLING SAFETY)
API_DISABLED = True
```

Change to:
```python
API_DISABLED = False
```

### Step 3: Verify No API Keys in Code

**CRITICAL**: Before re-enabling, ensure NO hardcoded API keys exist:

```bash
# Check for exposed keys
grep -r "GOOGLE_API_KEY" --include="*.py" .
grep -r "Bearer " --include="*.py" .
grep -r "sk-" --include="*.py" .
grep -r "api_key=" --include="*.py" . | grep -v "os.getenv"
```

---

## 📋 Project Structure & API Usage

### D1: Travel Assistant (Basic)
- **API**: Google Gemini 2.5 Flash
- **Cost**: FREE (10 requests/minute)
- **File**: `D1/travel-assistant/main.py`

### D2: Travel Assistant (Enhanced)
- **API**: Google Gemini 2.5 Flash + Prompt Templates
- **Cost**: FREE
- **File**: `D2/travel-assistant/main.py`

### D3: Travel Assistant (LangGraph)
- **API**: Google Gemini 2.5 Flash + State Graph
- **Cost**: FREE
- **File**: `D3/travel-assistant/main.py`

### D4: Travel RAG (Qdrant Vector DB)
- **APIs**: Google Gemini + Qdrant + Embeddings
- **Cost**: Varies (Qdrant: Free open-source)
- **File**: `D4/D4_RAG_Travel_Assistant/main.py`

### D5: Memory-Enhanced Travel Assistant
- **APIs**: Google Gemini + Mem0 + Redis
- **Cost**: Mem0 may have costs
- **File**: `D5/D5_assignment/main.py`

### D6: Travel RAG (Advanced)
- **APIs**: Embeddings + Qdrant + Redis + Prometheus + Langfuse
- **Cost**: Multiple (especially Langfuse)
- **File**: `D6/travel-rag-assistant/main.py`

### D7: Safety Guardrails
- **APIs**: Gemini + Guardrails Hub + Presidio
- **Cost**: FREE (Presidio is open-source)
- **File**: `D7/guardrails-assignment/app/main.py`

---

## 🔐 Safety Checklist Before Enabling APIs

- [ ] No hardcoded API keys in source code
- [ ] All keys in `.env` file (not in version control)
- [ ] `.env` file exists and is gitignored
- [ ] `.gitignore` includes `.env` entries
- [ ] Verified all API credentials are fresh/valid
- [ ] Set up API usage alerts in console
- [ ] Know your free tier limits for each API
- [ ] Have a plan for rate limiting

---

## 📊 Free Tier Limits (2026 Estimates)

| API | Free Tier | Monthly Cost |
|-----|-----------|------------|
| Google Gemini Flash | 10 req/min | FREE |
| Google Gemini Pro | 2 req/min | ~$10+ |
| Qdrant Cloud | 1GB + 1M vectors | FREE |
| Mem0 | Limited | $$$ |
| Langfuse | 10k events/month | FREE tier exists |
| Presidio | Open-source | FREE |

---

## 🛡️ Files Cleaned for GitHub

✅ Deleted:
- All `.env` files (configuration)
- All `.env.example` files (examples)
- All `__pycache__/` directories
- All `*.pyc` compiled files
- All `.cache/` embeddings
- All `*.zip` submission files
- All `output.txt` execution logs

✅ Preserved:
- Source code (`.py` files)
- Jupyter notebooks (`.ipynb`)
- Configuration templates
- Documentation (`README.md`)
- Dependency lists (`requirements.txt`)

---

## ⚠️ Environment Variables Never Commit

**CRITICAL**: The following should NEVER be in git:

```
GOOGLE_API_KEY
MEM0_API_KEY
QDRANT_API_KEY
REDIS_PASSWORD
PRESIDIO_API_KEY
OpenAI API Keys
Anthropic API Keys
```

**Create `.gitignore` with:**
```
.env
.env.local
.env.*.local
*.pyc
__pycache__/
.cache/
.venv/
venv/
node_modules/
```

---

## 🧪 Testing Without APIs

Run tests that DON'T require API calls:

```bash
# Test imports
python -c "import langchain; print('✅ Imports OK')"

# Test JSON loading
python -c "import json; json.load(open('data/travel_documents.json'))"

# Test Jupyter notebook parsing
jupyter nbconvert --to script D1/travel-assistant/D1-assignment.ipynb
```

---

## 📝 Notes

- **Date**: January 28, 2026
- **Status**: Repository ready for GitHub upload
- **Safety Level**: 🟢 MAXIMUM (All APIs disabled)
- **To Use**: Follow "Re-Enable APIs" section above

---

**Remember: This is a PUBLIC repository. Never commit API keys!**
