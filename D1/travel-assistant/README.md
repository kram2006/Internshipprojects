# ✈️ D1 Travel Assistant API

## 📖 Overview
This Day 1 project is a FastAPI travel assistant that compares two Gemini Flash configurations for concise vs detailed recommendations. It demonstrates request validation, concurrent model calls, and response benchmarking with latency and content comparison.

## ✅ Key Features
- FastAPI endpoint for travel recommendations
- Dual Gemini Flash configuration (`flash` and `pro` variants)
- Concurrent LLM execution using `asyncio.gather`
- Latency + response-length comparison metadata
- Request/response schema validation with Pydantic
- Companion `test_api.py` script for endpoint checks

## 🧰 Tech Stack
- Python
- FastAPI + Uvicorn
- LangChain Google GenAI (`gemini-2.5-flash`)
- Pydantic
- python-dotenv
- Jupyter Notebook (`D1-assignment.ipynb`)

## ⚙️ Setup Instructions
1. Open the project folder:
   ```bash
   cd D1/travel-assistant
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create `.env` and set variables:
   ```env
   GOOGLE_API_KEY=your_google_api_key
   API_PORT=8001
   ```

## ▶️ Running the Application
```bash
python main.py
```

Server starts on `http://localhost:8001` by default (or `API_PORT` from `.env`).

## 📡 API Endpoints
- `GET /` - service info
- `GET /health` - model and API-key health status
- `POST /travel-assistant` - generate `flash_response`, `pro_response`, and `comparison`

Example request:
```json
{
  "destination": "Tokyo, Japan",
  "travel_dates": "May 10 - May 20, 2025",
  "preferences": "I love sushi, anime, and traditional temples"
}
```

## 🧪 Testing
Run the script-based API checks:
```bash
python test_api.py
```

This writes detailed results to `output.txt`.

## 🗂️ Project Structure
```text
travel-assistant/
├── D1-assignment.ipynb
├── main.py
├── requirements.txt
├── test_api.py
└── README.md
```

## 🛠️ Troubleshooting
- **`GOOGLE_API_KEY` missing/placeholder:** set a real key in `.env`
- **Connection refused:** start `main.py` before running tests
- **Rate limit errors:** wait between repeated requests

## 📄 License / Attribution
Educational assignment project for internship learning.
