# 🔀 D3 Travel Assistant API (LangGraph)

## 📖 Overview
This Day 3 project implements a LangGraph-powered travel assistant with tool routing and stateful orchestration. It extracts origin/destination from user prompts, calls travel tools (flights/weather/attractions), and returns a synthesized response with tool usage details.

## ✅ Key Features
- LangGraph state machine with conditional routing
- Dynamic origin/destination extraction from free-form prompts
- Tool nodes for flights, weather, and attractions
- Final LLM summarization over tool outputs
- Built-in retry behavior for rate-limit-related errors
- Notebook companion in `D3_assignment.ipynb`

## 🧰 Tech Stack
- Python
- FastAPI + Uvicorn
- LangGraph + LangChain Google GenAI
- Pydantic
- python-dotenv
- Jupyter Notebook (`D3_assignment.ipynb`)

## ⚙️ Setup Instructions
1. Enter project:
   ```bash
   cd D3/travel-assistant
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create `.env`:
   ```env
   GOOGLE_API_KEY=your_google_api_key
   API_PORT=8001
   ```

## ▶️ Running the Application
```bash
python main.py
```

## 📡 API Endpoints
- `GET /` - service heartbeat message
- `POST /travel-assistant` - accepts a prompt and returns:
  - `response` (final travel guidance)
  - `used_tools` (tools used in routing flow)

Example request:
```json
{
  "prompt": "Find me flights to Tokyo and weather details for June"
}
```

## 🧪 Testing
Run:
```bash
python test_api.py
```

The test script validates response schema, tool list, and expected failure behavior for invalid payloads.

## 🗂️ Project Structure
```text
travel-assistant/
├── D3_assignment.ipynb
├── main.py
├── models_avaliable.py
├── requirements.txt
├── test_api.py
└── README.md
```

## 🛠️ Troubleshooting
- **Empty prompt rejected:** send non-empty `prompt` field
- **Slow responses:** the app intentionally includes sleeps to reduce rate-limit failures
- **API key issues:** verify `GOOGLE_API_KEY` in `.env`

## 📄 License / Attribution
Educational assignment project for internship learning.
