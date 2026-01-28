from pydantic import BaseModel, Field
from typing import Optional, List


class SafeChatRequest(BaseModel):
    """Request model for /safe-chat endpoint"""
    message: str = Field(..., description="User message to be processed safely")


class SafetyMeta(BaseModel):
    """Enhanced safety metadata"""
    blocked: bool = Field(..., description="Whether the request was blocked")
    reasons: List[str] = Field(default_factory=list, description="Safety violation reasons")
    details: Optional[str] = Field(None, description="Detailed explanation")
    redacted_input: Optional[str] = Field(None, description="Anonymized version of input if PII was detected")
    guardrails_engine: Optional[str] = Field(None, description="Which safety layer was triggered")
    detection_layer: Optional[str] = Field(None, description="Which validation layer caught the issue")


class SafeChatResponse(BaseModel):
    """Response model for /safe-chat endpoint"""
    answer: str = Field(..., description="AI response or safety refusal message")
    safety_meta: SafetyMeta = Field(..., description="Safety validation metadata")
