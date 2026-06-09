# 📚 Internship Mini Projects (D1–D7)

## 📖 Overview
This repository contains a structured GenAI learning path across seven assignments, from basic LLM APIs to production-style RAG and safety guardrails. Most projects expose FastAPI endpoints with companion `.py` scripts and `.ipynb` notebooks for learning and reproducibility.

## ✅ Repository Snapshot

- **Language composition:** **59.6% Python** and **40.4% Jupyter Notebook**
- **Primary focus:** Travel assistant systems, RAG pipelines, memory/caching, and safety guardrails
- **Project style:** API-first Python apps (`main.py`, `test_api.py`) with notebook walkthroughs (`*.ipynb`)

## ✨ Key Features
- Progressive project path from basic prompting to production-minded RAG and safety workflows
- Consistent FastAPI + Python implementation style across D1–D7
- Notebook-first learning support (`.ipynb`) alongside runnable scripts (`.py`)

## 🧰 Tech Stack
- Python, FastAPI, Pydantic, Uvicorn
- LangChain ecosystem (LangChain, LangGraph)
- Google Gemini models
- Qdrant, Redis, Mem0, Prometheus, Langfuse (project-dependent)
- Jupyter Notebook for guided assignment exploration

## 🗂️ Project Index

| Project | Focus | README |
|---|---|---|
| D1 | Basic Gemini-powered Travel Assistant | [D1/travel-assistant/README.md](D1/travel-assistant/README.md) |
| D2 | Prompt engineering + few-shot travel assistant | [D2/travel-assistant/README.md](D2/travel-assistant/README.md) |
| D3 | LangGraph workflow travel assistant | [D3/travel-assistant/README.md](D3/travel-assistant/README.md) |
| D4 | RAG travel assistant with Qdrant | [D4/D4_RAG_Travel_Assistant/README.md](D4/D4_RAG_Travel_Assistant/README.md) |
| D5 | Memory-enhanced assistant with Mem0 + Redis cache | [D5/D5_assignment/README.md](D5/D5_assignment/README.md) |
| D6 | Advanced travel RAG with fingerprint + semantic cache + observability | [D6/travel-rag-assistant/README.md](D6/travel-rag-assistant/README.md) |
| D7 | ML-based guardrails (PII, toxicity, injection defenses) | [D7/guardrails-assignment/README.md](D7/guardrails-assignment/README.md) |

## 🚀 Setup Instructions

### 1) Clone the repository
```bash
git clone https://github.com/kram2006/Internship_mini_projects.git
cd Internship_mini_projects
```

### 2) Enter a project folder
```bash
cd D1/travel-assistant
```

### 3) Install dependencies
```bash
pip install -r requirements.txt
```

### 4) Configure environment variables
Create a `.env` file in the selected project folder and add required API keys (for example `GOOGLE_API_KEY`).

## ▶️ Running the Applications

Most projects run with:

```bash
python main.py
```

Most APIs are available at `http://localhost:${API_PORT}` (default commonly `8001`), with Swagger docs at `/docs` when enabled.

## 🧪 Testing

Projects include script-based tests (for example `test_api.py`):

```bash
python test_api.py
```

> Note: several projects depend on external services/APIs (Gemini, Redis, Qdrant, Mem0, Langfuse), so tests require proper local setup.

## 📓 Notebook Resources

Each assignment includes Jupyter notebooks (`.ipynb`) that explain concepts and implementation decisions. Use these as guided learning resources before or alongside running the APIs.

## 🛠️ Troubleshooting

- **Module import errors:** run `pip install -r requirements.txt` in the correct project folder
- **Missing API key errors:** verify `.env` variables and restart the server
- **Port conflicts:** set a different `API_PORT` in `.env`
- **Service connection failures:** ensure Redis/Qdrant/Mem0/Langfuse services are running for advanced projects

## 📄 License / Attribution

This repository is maintained for educational internship assignments and learning purposes.
