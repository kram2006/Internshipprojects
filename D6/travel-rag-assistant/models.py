"""
Pydantic models for request/response validation
"""
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from fastapi import HTTPException

class TravelQueryRequest(BaseModel):
    """Request model for travel queries"""
    query: str = Field(..., min_length=1, description="User travel query")
    
    @field_validator('query')
    @classmethod
    def query_not_empty(cls, v):
        if not v or not v.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        return v.strip()

class Metadata(BaseModel):
    """Metadata for response tracking"""
    fingerprint_hit: bool = Field(default=False, description="Exact cache match")
    cache_hit: bool = Field(default=False, description="Any cache hit")
    trace_id: str = Field(..., description="LangFuse trace ID")
    memories_retrieved: List[str] = Field(default_factory=list, description="Retrieved memories")
    retrieved_context: List[str] = Field(default_factory=list, description="Retrieved context chunks")

class TravelQueryResponse(BaseModel):
    """Response model for travel queries"""
    response: str = Field(..., min_length=10, description="Generated response")
    source: str = Field(..., description="Response source: rag, semantic_cache, or fingerprint_cache")
    metadata: Metadata = Field(..., description="Response metadata")

class ErrorResponse(BaseModel):
    """Error response model"""
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
