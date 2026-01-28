from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langchain.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
import os
import time
import json
from typing import List, Dict

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI()

# Initialize Gemini 2.5 Flash (FREE model - available in 2026)
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",  # ✅ Current FREE model
    google_api_key=os.getenv("GOOGLE_API_KEY"),
    temperature=0.7
)

# ============================================================================
# RATE LIMITING HELPER
# ============================================================================

def call_llm_with_delay(llm, prompt, delay_seconds=4):
    """
    Call LLM and wait to avoid rate limits
    Free tier: 15 requests per minute = 1 request every 4 seconds
    """
    try:
        result = llm.invoke(prompt)
        time.sleep(delay_seconds)
        return result
    except Exception as e:
        if "429" in str(e) or "quota" in str(e).lower():
            print(f"Rate limit hit! Waiting 60 seconds...")
            time.sleep(60)
            return llm.invoke(prompt)
        else:
            raise e

# ============================================================================
# TASK 1: PROMPT TEMPLATES
# ============================================================================

flight_template = PromptTemplate(
    input_variables=["destination", "travel_dates", "preferences", "examples"],
    template="""You are a travel assistant. Recommend flights.

{examples}

Destination: {destination}
Dates: {travel_dates}
Preferences: {preferences}

Provide flight recommendations with airlines, prices, and tips."""
)

hotel_template = PromptTemplate(
    input_variables=["destination", "travel_dates", "preferences", "examples"],
    template="""You are a travel assistant. Recommend hotels.

{examples}

Destination: {destination}
Dates: {travel_dates}
Preferences: {preferences}

Provide hotel recommendations with names, prices, and amenities."""
)

itinerary_template = PromptTemplate(
    input_variables=["destination", "travel_dates", "preferences", "examples"],
    template="""You are a travel assistant. Create a day-by-day itinerary.

{examples}

Destination: {destination}
Dates: {travel_dates}
Preferences: {preferences}

Create a detailed daily itinerary with activities and timings."""
)

# ============================================================================
# TASK 3: FEW-SHOT EXAMPLES
# ============================================================================

FEW_SHOT_DB = [
    {
        "destination": "Paris",
        "example": "Example: Paris trip - Air France $700, Hotel Louvre $200/night, Visit Eiffel Tower and museums"
    },
    {
        "destination": "Tokyo",
        "example": "Example: Tokyo trip - ANA Airlines $900, Shinjuku hotels $150/night, Explore temples and food markets"
    },
    {
        "destination": "New York",
        "example": "Example: NYC trip - Delta $400, Midtown hotel $250/night, Visit Times Square and Central Park"
    }
]

def get_few_shot_examples(destination: str) -> tuple:
    """Select relevant examples based on destination"""
    selected = []
    selected_strings = []
    
    # Try to match destination
    for item in FEW_SHOT_DB:
        if item["destination"].lower() in destination.lower():
            selected.append(item)
            selected_strings.append(json.dumps(item))
            break
    
    # Add one more random example
    for item in FEW_SHOT_DB:
        if item not in selected:
            selected.append(item)
            selected_strings.append(json.dumps(item))
            break
    
    # Format for prompt
    examples_text = "\n".join([ex["example"] for ex in selected])
    
    return examples_text, selected_strings

# ============================================================================
# TASK 2: REQUEST/RESPONSE MODELS
# ============================================================================

class TravelRequest(BaseModel):
    destination: str
    travel_dates: str
    preferences: str

class TravelResponse(BaseModel):
    flight_recommendations: str
    hotel_recommendations: str
    itinerary: str
    token_usage: int
    latency_ms: float
    prompt_templates: Dict[str, str]
    selected_few_shot_examples: List[str]

# ============================================================================
# MAIN ENDPOINT
# ============================================================================

@app.post("/travel-assistant", response_model=TravelResponse)
async def travel_assistant(request: TravelRequest):
    start_time = time.time()
    
    # Get few-shot examples
    examples_text, examples_list = get_few_shot_examples(request.destination)
    
    total_tokens = 0
    
    # Generate flight recommendations (with rate limiting)
    flight_prompt = flight_template.format(
        destination=request.destination,
        travel_dates=request.travel_dates,
        preferences=request.preferences,
        examples=examples_text
    )
    flight_result = call_llm_with_delay(llm, flight_prompt, delay_seconds=4)
    flight_text = flight_result.content
    total_tokens += len(flight_prompt) // 4 + len(flight_text) // 4
    
    # Generate hotel recommendations (with rate limiting)
    hotel_prompt = hotel_template.format(
        destination=request.destination,
        travel_dates=request.travel_dates,
        preferences=request.preferences,
        examples=examples_text
    )
    hotel_result = call_llm_with_delay(llm, hotel_prompt, delay_seconds=4)
    hotel_text = hotel_result.content
    total_tokens += len(hotel_prompt) // 4 + len(hotel_text) // 4
    
    # Generate itinerary (with rate limiting)
    itinerary_prompt = itinerary_template.format(
        destination=request.destination,
        travel_dates=request.travel_dates,
        preferences=request.preferences,
        examples=examples_text
    )
    itinerary_result = call_llm_with_delay(llm, itinerary_prompt, delay_seconds=4)
    itinerary_text = itinerary_result.content
    total_tokens += len(itinerary_prompt) // 4 + len(itinerary_text) // 4
    
    # Calculate latency
    latency_ms = (time.time() - start_time) * 1000
    
    return TravelResponse(
        flight_recommendations=flight_text,
        hotel_recommendations=hotel_text,
        itinerary=itinerary_text,
        token_usage=total_tokens,
        latency_ms=latency_ms,
        prompt_templates={
            "flight_template": flight_template.template,
            "hotel_template": hotel_template.template,
            "itinerary_template": itinerary_template.template
        },
        selected_few_shot_examples=examples_list
    )

@app.get("/")
async def root():
    return {"message": "Travel Assistant API"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("API_PORT", 8001))
    uvicorn.run(app, host="127.0.0.1", port=port)
