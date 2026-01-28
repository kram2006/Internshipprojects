"""
FastAPI application for Travel RAG Assistant
"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager
import time
import uvicorn

from models import TravelQueryRequest, TravelQueryResponse, ErrorResponse, Metadata
from config import get_settings
from rag.rag_pipeline import get_rag_pipeline
from cache.redis_cache import get_redis_cache
from cache.semantic_cache import get_semantic_cache
from monitoring.prometheus_metrics import get_metrics_tracker

# Initialize settings
settings = get_settings()

# Global component references
rag_pipeline = None
redis_cache = None
semantic_cache = None
metrics_tracker = None

# Lifespan context manager
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup resources"""
    global rag_pipeline, redis_cache, semantic_cache, metrics_tracker
    
    print("🚀 Starting Travel RAG Assistant")
    print("=" * 60)
    
    # Initialize components
    rag_pipeline = get_rag_pipeline()
    redis_cache = get_redis_cache()
    semantic_cache = get_semantic_cache()
    metrics_tracker = get_metrics_tracker()
    
    print("✅ All components initialized")
    print(f"📡 API ready at http://{settings.API_HOST}:{settings.API_PORT}")
    print("=" * 60)
    
    yield
    
    print("\n👋 Shutting down...")
    # Flush any pending traces
    from monitoring.langfuse_tracing import get_langfuse_tracer
    tracer = get_langfuse_tracer()
    tracer.flush()
    print("📤 Final flush to LangFuse completed")

# Create FastAPI app
app = FastAPI(
    title="Travel RAG Assistant",
    description="LLM-powered travel assistant with RAG, caching, and observability",
    version="2.1.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Convert 422 validation errors to 400 Bad Request"""
    return JSONResponse(
        status_code=400,
        content={"detail": exc.errors()}
    )

@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """Handle validation errors with 400 status"""
    return JSONResponse(
        status_code=400,
        content={"detail": str(exc)}
    )

@app.post("/rag-travel-assistant", response_model=TravelQueryResponse)
async def rag_travel_assistant(request: TravelQueryRequest):
    """
    Generate contextual travel response using RAG
    
    Process:
    1. Check fingerprint cache (exact match)
    2. Check semantic cache (similar queries)
    3. Run RAG pipeline (retrieve + generate)
    4. Cache the result
    """
    start_time = time.time()
    query = request.query
    
    try:
        # Track request
        metrics_tracker.track_request("processing")
        
        # 1. Check fingerprint cache
        fingerprint_cached = redis_cache.get(query)
        if fingerprint_cached:
            metrics_tracker.track_cache_hit("fingerprint")
            metrics_tracker.track_duration("fingerprint_cache", time.time() - start_time)
            metrics_tracker.complete_request()
            
            return TravelQueryResponse(
                response=fingerprint_cached["response"],
                source="fingerprint_cache",
                metadata=Metadata(
                    fingerprint_hit=True,
                    cache_hit=True,
                    trace_id=fingerprint_cached.get("trace_id", "cached"),
                    memories_retrieved=[],
                    retrieved_context=fingerprint_cached.get("context", [])
                )
            )
        
        # 2. Check semantic cache
        semantic_result = semantic_cache.get(query)
        if semantic_result:
            cached_response, similarity = semantic_result
            metrics_tracker.track_cache_hit("semantic")
            metrics_tracker.track_duration("semantic_cache", time.time() - start_time)
            metrics_tracker.complete_request()
            
            return TravelQueryResponse(
                response=cached_response["response"],
                source="semantic_cache",
                metadata=Metadata(
                    fingerprint_hit=False,
                    cache_hit=True,
                    trace_id=cached_response.get("trace_id", "cached"),
                    memories_retrieved=[],
                    retrieved_context=cached_response.get("context", [])
                )
            )
        
        # 3. Run RAG pipeline
        print(f"\n💡 No cache hit, running RAG for: '{query}'")
        result = rag_pipeline.run(query)
        
        # Extract context
        retrieved_context = [doc["text"] for doc in result["retrieved_documents"]]
        
        # Prepare response
        response_data = {
            "response": result["response"],
            "trace_id": result["trace_id"],
            "context": retrieved_context
        }
        
        # Cache the result
        redis_cache.set(query, response_data)
        semantic_cache.set(query, response_data)
        
        # Track metrics
        duration = time.time() - start_time
        metrics_tracker.track_duration("rag", duration)
        metrics_tracker.track_request("rag")
        metrics_tracker.complete_request()
        
        # Alert if high latency
        if duration > 3.0:
            print(f"⚠️  HIGH LATENCY ALERT: {duration:.2f}s > 3s threshold")
        
        return TravelQueryResponse(
            response=result["response"],
            source="rag",
            metadata=Metadata(
                fingerprint_hit=False,
                cache_hit=False,
                trace_id=result["trace_id"],
                memories_retrieved=[],
                retrieved_context=retrieved_context
            )
        )
    
    except Exception as e:
        metrics_tracker.track_error(type(e).__name__)
        metrics_tracker.complete_request()
        print(f"❌ Error processing request: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "travel-rag-assistant"}

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    metrics_data = metrics_tracker.get_metrics()
    return Response(
        content=metrics_data,
        media_type=metrics_tracker.get_content_type()
    )

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True
    )
