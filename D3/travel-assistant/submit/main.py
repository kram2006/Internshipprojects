# main.py — Travel Assistant API using LangGraph + Gemini (Sync + Sleep to avoid rate limits)

import os
import time
from typing import Dict, List, Any, TypedDict
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langgraph.graph import StateGraph, END
from langchain_google_genai import ChatGoogleGenerativeAI

# ======================================================
# Load environment variables
# ======================================================
load_dotenv()
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
API_PORT = int(os.getenv("API_PORT", 8001))

# ======================================================
# FastAPI initialization
# ======================================================
app = FastAPI(title="Travel Assistant API — Dynamic Origin")

# ======================================================
# Gemini initialization
# ======================================================
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=GOOGLE_API_KEY,
    temperature=0.7
)

# ======================================================
# LLM wrapper with sleep + retry
# ======================================================
def llm_call(prompt: str) -> str:
    time.sleep(2)   # prevent rate limits before every call

    retries = 3
    for i in range(retries):
        try:
            result = llm.invoke(prompt)
            return result.content

        except Exception as e:
            err = str(e)
            if "429" in err or "RESOURCE_EXHAUSTED" in err:
                wait = 20 + (i * 10)
                print(f"[Rate Limited] Waiting {wait}s...")
                time.sleep(wait)
            else:
                return f"LLM Error: {err}"

    return "LLM Error: Rate limit exceeded after retries."


# ======================================================
# Extract ORIGIN + DESTINATION
# ======================================================
def extract_locations(user_prompt: str) -> Dict[str, str]:

    prompt = f"""
Extract the **origin city** and **destination city/country** from this travel request:

"{user_prompt}"

Respond ONLY in JSON format as:
{{
  "origin": "...",
  "destination": "..."
}}

If the origin is NOT mentioned, set:
"origin": "New Delhi"
"""

    raw = llm_call(prompt)
    raw = raw.replace("```json", "").replace("```", "").strip()

    import json
    try:
        data = json.loads(raw)
        return {
            "origin": data.get("origin", "New Delhi").title(),
            "destination": data.get("destination", "").title()
        }
    except:
        return {
            "origin": "New Delhi",
            "destination": "Unknown Destination"
        }


# ======================================================
# AI Power Tools (with sleep inside)
# ======================================================
def tool_flights(origin: str, destination: str) -> Dict[str, Any]:
    time.sleep(2)  # sleep before calling model
    prompt = f"""
Generate realistic flight options from {origin} to {destination}.
Return ONLY JSON list of:
[
  {{
    "airline": "...",
    "flight_number": "...",
    "departure_time": "...",
    "duration": "...",
    "price_usd": "..."
  }}
]
Generate 2-3 options.
"""
    data = llm_call(prompt)
    return {"tool": "ai_flight_tool", "origin": origin, "destination": destination, "data": data}


def tool_weather(destination: str) -> Dict[str, Any]:
    time.sleep(2)
    prompt = f"""
Generate a realistic 5-day weather forecast for {destination}.
Return ONLY JSON list:
[
  {{
    "day": 1,
    "condition": "...",
    "high_c": ...,
    "low_c": ...
  }},
  ...
]
"""
    data = llm_call(prompt)
    return {"tool": "ai_weather_tool", "destination": destination, "data": data}


def tool_attractions(destination: str) -> Dict[str, Any]:
    time.sleep(2)
    prompt = f"""
List top tourist attractions in {destination}.
Return ONLY JSON list:
[
  {{
    "name": "...",
    "description": "..."
  }},
  ...
]
"""
    data = llm_call(prompt)
    return {"tool": "ai_attractions_tool", "destination": destination, "data": data}


# ======================================================
# LangGraph State
# ======================================================
class TravelState(TypedDict):
    prompt: str
    origin: str
    destination: str
    used_tools: List[str]
    tool_outputs: List[Dict[str, Any]]
    response: str


# ======================================================
# Routing Logic
# ======================================================
def route(state: TravelState) -> str:
    p = state["prompt"].lower()

    if "flight" in p or "ticket" in p:
        return "node_flights"
    if "weather" in p or "temperature" in p:
        return "node_weather"
    if "attraction" in p or "visit" in p or "places" in p:
        return "node_attractions"

    return "node_all"  # use all tools


# ======================================================
# Graph Nodes (Sync + Sleeps)
# ======================================================
def node_flights(state: TravelState) -> TravelState:
    result = tool_flights(state["origin"], state["destination"])
    state["used_tools"].append("ai_flight_tool")
    state["tool_outputs"].append(result)
    time.sleep(1)
    return state


def node_weather(state: TravelState) -> TravelState:
    result = tool_weather(state["destination"])
    state["used_tools"].append("ai_weather_tool")
    state["tool_outputs"].append(result)
    time.sleep(1)
    return state


def node_attractions(state: TravelState) -> TravelState:
    result = tool_attractions(state["destination"])
    state["used_tools"].append("ai_attractions_tool")
    state["tool_outputs"].append(result)
    time.sleep(1)
    return state


def node_all(state: TravelState) -> TravelState:
    state = node_flights(state)
    time.sleep(2)
    state = node_weather(state)
    time.sleep(2)
    state = node_attractions(state)
    return state


# ======================================================
# Final LLM Summary
# ======================================================
def node_llm(state: TravelState) -> TravelState:
    prompt = f"""
User Query: "{state['prompt']}"

Origin: {state['origin']}
Destination: {state['destination']}

Tool outputs:
{state['tool_outputs']}

Write a friendly, helpful travel guide summary.
"""
    state["response"] = llm_call(prompt)
    return state


# ======================================================
# Build Graph
# ======================================================
def build_graph():
    g = StateGraph(TravelState)

    g.add_node("node_flights", node_flights)
    g.add_node("node_weather", node_weather)
    g.add_node("node_attractions", node_attractions)
    g.add_node("node_all", node_all)
    g.add_node("node_llm", node_llm)

    g.set_conditional_entry_point(route, {
        "node_flights": "node_flights",
        "node_weather": "node_weather",
        "node_attractions": "node_attractions",
        "node_all": "node_all"
    })

    g.add_edge("node_flights", "node_llm")
    g.add_edge("node_weather", "node_llm")
    g.add_edge("node_attractions", "node_llm")
    g.add_edge("node_all", "node_llm")
    g.add_edge("node_llm", END)

    return g.compile()


# ======================================================
# API Models
# ======================================================
class TravelRequest(BaseModel):
    prompt: str

class TravelResponse(BaseModel):
    response: str
    used_tools: List[str]


# ======================================================
# Endpoint
# ======================================================
@app.post("/travel-assistant", response_model=TravelResponse)
async def travel_assistant(req: TravelRequest):

    if req.prompt.strip() == "":
        raise HTTPException(status_code=422, detail="Prompt cannot be empty")

    # Extract origin + destination
    loc = extract_locations(req.prompt)

    state: TravelState = {
        "prompt": req.prompt,
        "origin": loc["origin"],
        "destination": loc["destination"],
        "used_tools": [],
        "tool_outputs": [],
        "response": ""
    }

    graph = build_graph()
    final = graph.invoke(state)

    return TravelResponse(
        response=final["response"],
        used_tools=final["used_tools"]
    )


@app.get("/")
def home():
    return {"status": "Travel Assistant API with Dynamic Origin is running"}


# ======================================================
# Run server
# ======================================================
if __name__ == "__main__":
    import uvicorn
    print(f"Running on port {API_PORT}")
    uvicorn.run(app, host="127.0.0.1", port=API_PORT)
