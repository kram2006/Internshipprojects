"""
FastAPI Endpoint
REST API for Travel RAG Assistant
"""

import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from src.qdrant_setup import setup_qdrant
from src.retriever import HybridRetriever
from src.rag_pipeline import RAGPipeline
from src.graph import RAGGraph

# Request model (matches assignment spec)
class QueryRequest(BaseModel):
    query: str = Field(..., description="User query about travel information")
    country: Optional[str] = Field(None, description="Filter by country name")
    category: Optional[str] = Field(None, description="Filter by category (visa/laws/culture/tips)")
    top_k: Optional[int] = Field(3, ge=1, le=10, description="Number of documents to retrieve (1-10)")

# Response model - FIXED to match test expectations
class RetrievedContext(BaseModel):
    id: str = Field(..., description="Document ID")
    text: str = Field(..., description="Document text content")
    score: float = Field(..., description="Relevance score")

class QueryResponse(BaseModel):
    answer: str = Field(..., description="Generated answer")
    retrieved_context: List[RetrievedContext] = Field(..., description="Retrieved context documents")
    debug: Optional[Dict] = Field(None, description="Optional debug information")

# Initialize FastAPI
app = FastAPI(
    title="Travel RAG Assistant API",
    description="AI-powered travel information assistant using RAG (Day 4 Assignment)",
    version="1.0.0"
)

# Global instances (initialized on startup)
qdrant_client = None
rag_graph = None

@app.on_event("startup")
async def startup_event():
    """
    Initialize components on startup
    """
    global qdrant_client, rag_graph
    
    print("\n" + "="*60)
    print("  INITIALIZING TRAVEL RAG ASSISTANT API")
    print("="*60 + "\n")
    
    # Setup Qdrant
    qdrant_client = setup_qdrant()
    
    # Create RAG components
    retriever = HybridRetriever(qdrant_client)
    rag_pipeline = RAGPipeline(retriever, model_name="gemini-2.5-flash")
    rag_graph = RAGGraph(rag_pipeline)
    
    print("\n" + "="*60)
    print("  ✅ API READY")
    print("="*60 + "\n")

@app.get("/")
async def root():
    """
    Root endpoint - API info
    """
    return {
        "name": "Travel RAG Assistant API (Day 4)",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "POST /rag-travel": "Ask travel questions (Main endpoint)",
            "GET /health": "Health check"
        }
    }

@app.get("/health")
async def health():
    """
    Health check endpoint
    """
    return {
        "status": "healthy",
        "qdrant": "connected" if qdrant_client else "not initialized",
        "rag_graph": "initialized" if rag_graph else "not initialized"
    }

@app.post("/rag-travel", response_model=QueryResponse)
async def rag_travel(request: QueryRequest):
    """
    Main RAG endpoint for travel queries (Assignment D4 specification)
    
    Example request:
    ```json
    {
        "query": "What are the visa requirements for Japan?"
    }
    ```
    
    Optional filters:
    ```json
    {
        "query": "What are the visa requirements for Japan?",
        "country": "Japan",
        "category": "visa",
        "top_k": 3
    }
    ```
    """
    if not rag_graph:
        raise HTTPException(
            status_code=503,
            detail="RAG system not initialized. Please try again."
        )
    
    try:
        # Run RAG workflow
        result = rag_graph.invoke(
            query=request.query,
            country=request.country,
            category=request.category,
            top_k=request.top_k or 3
        )
        
        # Format response to match test expectations
        retrieved_context = [
            RetrievedContext(
                id=doc["doc_id"],
                text=doc["text"],
                score=doc.get("hybrid_score", doc.get("score", 0))
            )
            for doc in result.get("retrieved_docs", [])
        ]
        
        return QueryResponse(
            answer=result["answer"],
            retrieved_context=retrieved_context,
            debug={
                "query": result["query"],
                "num_sources": result["num_sources"],
                "sources_metadata": result["sources"]
            }
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error processing query: {str(e)}"
        )

# For running directly
if __name__ == "__main__":
    import uvicorn
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    port = int(os.getenv("API_PORT", 8001))
    
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=port,
        reload=True
    )
