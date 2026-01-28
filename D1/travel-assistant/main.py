"""
Travel Assistant API using Google Gemini Models
FREE TIER OPTIMIZED - Using Flash model with different temperatures
"""

import os
import time
import asyncio
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Validate API key
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GOOGLE_API_KEY or GOOGLE_API_KEY == "placeholder":
    logger.error("❌ GOOGLE_API_KEY not configured properly!")
    raise ValueError("Set GOOGLE_API_KEY in .env file with real API key")

# Initialize FastAPI
app = FastAPI(
    title="Travel Assistant API",
    version="1.0.0",
    description="API for travel recommendations using Gemini models"
)

# Initialize Gemini Models - BOTH USING FREE FLASH MODEL
try:
    # Flash model - Fast, concise responses (higher temperature)
    flash_model = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",  # ✅ FREE model (10 RPM)
        google_api_key=GOOGLE_API_KEY,
        temperature=0.5,  # Lower temperature = more focused
        max_tokens=1000,  # Shorter responses
        timeout=30.0
    )
    logger.info("✅ Gemini Flash initialized (Free Tier)")
    
    # "Pro" model - Actually Flash with different settings for detailed responses
    pro_model = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",  # ✅ Same FREE model
        google_api_key=GOOGLE_API_KEY,
        temperature=0.9,  # Higher temperature = more creative/detailed
        max_tokens=2000,  # Longer responses
        timeout=60.0
    )
    logger.info("✅ Gemini Pro (Flash variant) initialized (Free Tier)")
except Exception as e:
    logger.error(f"❌ Model initialization failed: {e}")
    raise

# Pydantic Models
class TravelRequest(BaseModel):
    destination: str = Field(..., min_length=2, example="Tokyo, Japan")
    travel_dates: str = Field(..., min_length=5, example="May 10 - May 20, 2025")
    preferences: str = Field(..., min_length=5, example="I love sushi, anime, and traditional temples")
    
    @validator('destination', 'travel_dates', 'preferences')
    def check_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Field cannot be empty')
        return v.strip()

class ComparisonData(BaseModel):
    flash_latency_ms: float
    pro_latency_ms: float
    summary: str

class TravelResponse(BaseModel):
    flash_response: str
    pro_response: str
    comparison: ComparisonData

# Helper function for model invocation
async def invoke_model_async(model, prompt: str, model_name: str) -> tuple[str, float]:
    """Invoke model and measure precise latency"""
    try:
        start = time.perf_counter()
        result = await asyncio.to_thread(model.invoke, prompt)
        end = time.perf_counter()
        latency_ms = (end - start) * 1000
        
        response_text = result.content if hasattr(result, 'content') else str(result)
        logger.info(f"{model_name}: {latency_ms:.2f}ms ({len(response_text)} chars)")
        
        return response_text, latency_ms
    except Exception as e:
        logger.error(f"{model_name} error: {e}")
        raise HTTPException(status_code=500, detail=f"{model_name} failed: {str(e)}")

# Main Endpoint
@app.post("/travel-assistant", response_model=TravelResponse)
async def travel_assistant(request: TravelRequest):
    """
    Generate travel recommendations using Gemini Flash with different configurations.
    Flash variant: Faster, concise responses
    Pro variant: More detailed, comprehensive responses
    """
    logger.info(f"📍 Processing: {request.destination}")
    
    try:
        # Flash prompt - More concise
        flash_prompt = f"""You are a travel advisor. Provide concise recommendations for {request.destination}.

Destination: {request.destination}
Dates: {request.travel_dates}
Preferences: {request.preferences}

Provide brief recommendations for {request.destination} covering:
1. Top 3 attractions in {request.destination}
2. Must-try food in {request.destination}
3. Where to stay in {request.destination}
4. Travel tips for {request.destination}

Keep it concise and practical."""

        # Pro prompt - More detailed
        pro_prompt = f"""You are an expert travel advisor. Provide comprehensive, detailed recommendations for {request.destination}.

**Trip Details:**
- Destination: {request.destination}
- Travel Dates: {request.travel_dates}
- Traveler Preferences: {request.preferences}

**Please provide detailed recommendations for {request.destination} covering:**

1. **Top Attractions in {request.destination}**: Must-visit landmarks and experiences with descriptions
2. **Dining Recommendations**: Specific restaurants and local cuisine to try in {request.destination}
3. **Accommodation Options**: Where to stay in {request.destination} with price ranges
4. **Cultural Tips**: Local customs, etiquette, and cultural insights for {request.destination}
5. **Practical Advice**: Transportation options, best times to visit, money-saving tips for {request.destination}
6. **Budget Estimate**: Detailed daily cost breakdown for traveling to {request.destination}

Make your recommendations specific to {request.destination} and personalized for: {request.preferences}

Provide comprehensive, actionable advice with specific venue names and practical details."""

        # Call both models concurrently
        flash_task = invoke_model_async(flash_model, flash_prompt, "Flash")
        pro_task = invoke_model_async(pro_model, pro_prompt, "Pro")
        
        (flash_response, flash_latency), (pro_response, pro_latency) = await asyncio.gather(
            flash_task, pro_task
        )
        
        # Generate comparison summary
        speed_diff = abs(flash_latency - pro_latency)
        speed_winner = "Flash" if flash_latency < pro_latency else "Pro"
        speed_percent = (speed_diff / max(flash_latency, pro_latency)) * 100
        
        flash_len = len(flash_response)
        pro_len = len(pro_response)
        detail_winner = "Pro" if pro_len > flash_len else "Flash"
        detail_diff = abs(pro_len - flash_len)
        
        # Comparison summary mentioning both models
        comparison_summary = (
            f"Performance Analysis: Gemini Flash completed in {flash_latency:.2f}ms while "
            f"Gemini Pro variant took {pro_latency:.2f}ms, making {speed_winner} {speed_percent:.1f}% faster. "
            f"Content Analysis: Gemini {detail_winner} provided {detail_diff} more characters "
            f"({max(flash_len, pro_len)} vs {min(flash_len, pro_len)}). "
            f"Flash model prioritizes speed and conciseness, delivering quick responses. "
            f"Pro variant focuses on comprehensive depth and detailed analysis. "
            f"Both successfully generated recommendations for {request.destination}."
        )
        
        logger.info(f"✅ Completed - Flash: {flash_latency:.0f}ms, Pro: {pro_latency:.0f}ms")
        
        return TravelResponse(
            flash_response=flash_response,
            pro_response=pro_response,
            comparison=ComparisonData(
                flash_latency_ms=round(flash_latency, 2),
                pro_latency_ms=round(pro_latency, 2),
                summary=comparison_summary
            )
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

# Health check endpoints
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "Travel Assistant API",
        "status": "healthy",
        "version": "1.0.0",
        "endpoint": "/travel-assistant",
        "note": "Using Gemini 2.5 Flash (Free Tier) with different configurations"
    }

@app.get("/health")
async def health():
    """Health check"""
    return {
        "status": "healthy",
        "models": ["gemini-2.5-flash (Flash variant)", "gemini-2.5-flash (Pro variant)"],
        "free_tier": True,
        "api_configured": bool(GOOGLE_API_KEY and GOOGLE_API_KEY != "placeholder")
    }

# Run server
if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("API_PORT", 8001))
    logger.info(f"🚀 Starting on http://localhost:{port}")
    logger.info(f"📚 Docs at http://localhost:{port}/docs")
    logger.info(f"💰 Using FREE Gemini 2.5 Flash model only")
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")
