from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os

from .models import SafeChatRequest, SafeChatResponse, SafetyMeta
from .safety_guardrails import SafetyGuardrails

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="ML-Based Safety Guardrails API",
    version="2.0.0",
    description="Production-grade safety API using Guardrails Hub + Presidio + Gemini (NO OpenAI)"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize safety guardrails
try:
    guardrails = SafetyGuardrails()
except Exception as e:
    print(f"❌ Error initializing guardrails: {e}")
    raise


@app.get("/")
async def root():
    """API information endpoint"""
    return {
        "status": "healthy",
        "message": "ML-Based Safety Guardrails API",
        "version": "2.0.0",
        "safety_layers": [
            "Layer 1: Presidio NER (PII Detection)",
            "Layer 2: Guardrails Hub DetectPII",
            "Layer 3: Guardrails Hub ToxicLanguage",
            "Layer 4: Gemini Built-in Safety (includes prompt injection protection)"
        ],
        "features": [
            "NO OpenAI dependency",
            "NO hardcoded keywords",
            "ML-based detection only",
            "PII anonymization"
        ]
    }


@app.post(
    "/safe-chat",
    response_model=SafeChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Safe chat with ML-based guardrails",
    description="Multi-layer ML safety validation: Presidio NER → Guardrails Hub → Gemini"
)
async def safe_chat(request: SafeChatRequest):
    """
    Process user message through 4 layers of ML-based safety validation
    
    Returns AI response if safe, or detailed safety rejection
    """
    try:
        # Validate input
        if not request.message or not request.message.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message cannot be empty"
            )
        
        # Process through safety layers
        result = await guardrails.safe_chat(request.message)
        
        # Build response
        response = SafeChatResponse(
            answer=result["answer"],
            safety_meta=SafetyMeta(**result["safety_meta"])
        )
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        return SafeChatResponse(
            answer="An unexpected error occurred.",
            safety_meta=SafetyMeta(
                blocked=True,
                reasons=["internal_error"],
                details=f"Internal error: {str(e)}",
                guardrails_engine="Error Handler",
                detection_layer="Exception caught"
            )
        )


@app.get("/health")
async def health_check():
    """Detailed health check"""
    return {
        "status": "healthy",
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY")),
        "guardrails_active": guardrails is not None,
        "safety_stack": "Presidio NER + Guardrails Hub + Gemini",
        "ml_based": True,
        "keyword_lists": False,
        "openai_dependency": False
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", 8001)),
        reload=True
    )
