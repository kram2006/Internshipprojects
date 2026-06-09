# 🧠 D2 Travel Assistant API (Prompt Engineering)

## 📖 Overview
This Day 2 project extends the travel assistant with prompt engineering and few-shot example selection. It produces flights, hotels, and itinerary outputs while returning prompt templates, selected examples, token usage, and latency metrics.

## ✅ Key Features
- PromptTemplate-based generation for flights, hotels, and itinerary
- Dynamic few-shot example selection by destination
- API response includes generated content + prompt/metric metadata
- Basic rate-limit handling with delayed model calls and retries
- FastAPI schema-based request/response handling
- Notebook walkthrough in `D2_assign.ipynb`

## 🧰 Tech Stack
- Python
- FastAPI + Uvicorn
- LangChain + PromptTemplate
- LangChain Google GenAI (`gemini-2.5-flash`)
- Pydantic
- python-dotenv
- Jupyter Notebook (`D2_assign.ipynb`)

## ⚙️ Setup Instructions
1. Open project directory:
   ```bash
   cd D2/travel-assistant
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
- `GET /` - basic API message
- `POST /travel-assistant` - generate structured travel plan and metrics

Example request:
```json
{
  "destination": "Paris, France",
  "travel_dates": "June 1 - June 10, 2025",
  "preferences": "museums and local food"
}
```

## 🧪 Testing
Run:
```bash
python test_api.py
```

The test script validates response schema and metric sanity, then writes logs to `output.txt`.

## 🗂️ Project Structure
```text
travel-assistant/
├── D2_assign.ipynb
├── main.py
├── requirements.txt
├── test_api.py
└── README.md
```

## 🛠️ Troubleshooting
- **`Connection refused` errors:** confirm server is running on configured `API_PORT`
- **Validation errors (422):** include all required fields (`destination`, `travel_dates`, `preferences`)
- **Rate limits (429):** retry after cooldown; script already includes delayed calls in app logic

## 📄 License / Attribution
Educational assignment project for internship learning.
