import os
import hashlib
from typing import Dict, List, Any, TypedDict, Optional
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from mem0 import MemoryClient
from langgraph.graph import StateGraph, START, END
import redis
import uvicorn
import uuid

# Load environment variables
load_dotenv()

# ============================================================
# CONFIGURATION
# ============================================================
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
API_PORT = int(os.getenv("API_PORT", "8001"))
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
MEM0_API_KEY = os.getenv("MEM0_API_KEY")

# Initialize FastAPI
app = FastAPI(title="Memory Travel Assistant API")

# ============================================================
# INITIALIZE COMPONENTS
# ============================================================

# Initialize Gemini LLM
llm = ChatGoogleGenerativeAI(
    model="gemini-1.5-flash",
    google_api_key=GOOGLE_API_KEY,
    temperature=0.7
)

# Initialize Redis (for fingerprinting only, NO semantic cache)
try:
    redis_client = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        decode_responses=True
    )
    redis_client.ping()
    print("✅ Redis connected successfully")
except Exception as e:
    print(f"⚠️ Redis connection failed: {e}")
    redis_client = None

# Initialize Mem0 Memory
if MEM0_API_KEY:
    print(f"🔑 Initializing Mem0 with API key: {MEM0_API_KEY[:10]}...")
    mem0 = MemoryClient(api_key=MEM0_API_KEY)
    print("✅ Mem0 initialized successfully")
else:
    print("⚠️ MEM0_API_KEY not set - memory features disabled")
    mem0 = None

# ============================================================
# FINGERPRINTING
# ============================================================

def generate_fingerprint(query: str, user_id: str) -> str:
    """Generate SHA256 hash fingerprint for query + user_id"""
    import re
    # Normalize: lowercase, remove punctuation, normalize whitespace
    normalized_query = query.lower()
    normalized_query = re.sub(r'[^\w\s]', '', normalized_query)
    normalized_query = ' '.join(normalized_query.split())
    
    combined = f"{user_id}:{normalized_query}"
    return hashlib.sha256(combined.encode()).hexdigest()

def check_fingerprint_cache(fingerprint: str) -> Dict[str, Any]:
    """Check if fingerprint exists in Redis"""
    if not redis_client:
        return {"hit": False}
    
    try:
        cached_response = redis_client.get(f"fingerprint:{fingerprint}")
        if cached_response:
            return {"hit": True, "response": cached_response}
    except Exception as e:
        print(f"⚠️ Redis get error: {e}")
    
    return {"hit": False}

def save_fingerprint_cache(fingerprint: str, response: str):
    """Save response with fingerprint key"""
    if not redis_client:
        return
    
    try:
        redis_client.setex(f"fingerprint:{fingerprint}", 3600, response)
    except Exception as e:
        print(f"⚠️ Redis save error: {e}")

# ============================================================
# LANGGRAPH STATE
# ============================================================

class GraphState(TypedDict):
    """State passed between LangGraph nodes"""
    query: str
    user_id: str
    memories: List[str]
    response: str
    source: str
    fingerprint_hit: bool
    cache_hit: bool

# ============================================================
# LANGGRAPH NODES
# ============================================================

def retrieve_memories_node(state: GraphState) -> GraphState:
    """Node 1: Retrieve relevant memories from Mem0"""
    print(f"\n🔍 [RETRIEVE] Searching memories for user: {state['user_id']}")
    print(f"🔍 [RETRIEVE] Query: {state['query']}")
    
    if not mem0:
        print("⚠️ [RETRIEVE] Mem0 not initialized - skipping memory retrieval")
        state["memories"] = []
        return state
    
    try:
        memories_response = mem0.search(state["query"], user_id=state["user_id"])
        print(f"🔍 [RETRIEVE] Raw response type: {type(memories_response)}")
        
        # Handle different response formats from Mem0
        memory_list = []
        
        if isinstance(memories_response, dict):
            # Response is a dictionary with 'results' key
            results = memories_response.get("results", [])
            if isinstance(results, list):
                for item in results:
                    if isinstance(item, dict):
                        memory_text = item.get("memory", "")
                        if memory_text:
                            memory_list.append(memory_text)
                    elif isinstance(item, str):
                        memory_list.append(item)
        
        elif isinstance(memories_response, list):
            # Response is directly a list
            for item in memories_response:
                if isinstance(item, dict):
                    memory_text = item.get("memory", "")
                    if memory_text:
                        memory_list.append(memory_text)
                elif isinstance(item, str):
                    memory_list.append(item)
        
        state["memories"] = memory_list
        print(f"✅ [RETRIEVE] Found {len(memory_list)} memories")
        
        for i, mem in enumerate(memory_list, 1):
            preview = mem[:100] + "..." if len(mem) > 100 else mem
            print(f"   Memory {i}: {preview}")
            
    except Exception as e:
        print(f"❌ [RETRIEVE] Memory retrieval error: {type(e).__name__}: {e}")
        state["memories"] = []
    
    return state

def generate_response_node(state: GraphState) -> GraphState:
    """Node 2: Generate response using LLM with memory context"""
    print(f"\n🤖 [GENERATE] Generating response...")
    print(f"🤖 [GENERATE] Using {len(state['memories'])} memories as context")
    
    # Build context from memories
    context = ""
    if state["memories"]:
        context = "Relevant past conversation context:\n"
        for memory in state["memories"]:
            context += f"- {memory}\n"
        print(f"🤖 [GENERATE] Context available")
    else:
        print(f"🤖 [GENERATE] No memory context available")
    
    # Create prompt
    prompt = f"""You are a helpful travel assistant. Use the provided context to personalize your response.

{context}

User query: {state["query"]}

Provide a helpful, contextual travel recommendation."""
    
    # Generate response
    try:
        response = llm.invoke(prompt)
        state["response"] = response.content
        state["source"] = "llm"
        print(f"✅ [GENERATE] Response generated ({len(response.content)} chars)")
    except Exception as e:
        print(f"❌ [GENERATE] Error: {e}")
        state["response"] = "I apologize, but I'm having trouble generating a response right now. Please try again."
        state["source"] = "error"
    
    return state

def save_memory_node(state: GraphState) -> GraphState:
    """Node 3: Save interaction to Mem0"""
    print(f"\n💾 [SAVE] Saving memory for user: {state['user_id']}")
    
    if not mem0:
        print("⚠️ [SAVE] Mem0 not initialized - skipping memory save")
        return state
    
    try:
        messages = [
            {"role": "user", "content": state["query"]},
            {"role": "assistant", "content": state["response"]}
        ]
        
        print(f"💾 [SAVE] Saving conversation to Mem0...")
        
        result = mem0.add(messages, user_id=state["user_id"])
        
        print(f"✅ [SAVE] Memory saved successfully!")
        print(f"✅ [SAVE] Result: {result}")
        
    except Exception as e:
        print(f"❌ [SAVE] Memory save error: {type(e).__name__}: {e}")
    
    return state

# ============================================================
# BUILD LANGGRAPH WORKFLOW
# ============================================================

def build_workflow():
    """Build LangGraph workflow"""
    workflow = StateGraph(GraphState)
    
    # Add nodes
    workflow.add_node("retrieve_memories", retrieve_memories_node)
    workflow.add_node("generate_response", generate_response_node)
    workflow.add_node("save_memory", save_memory_node)
    
    # Add edges
    workflow.add_edge(START, "retrieve_memories")
    workflow.add_edge("retrieve_memories", "generate_response")
    workflow.add_edge("generate_response", "save_memory")
    workflow.add_edge("save_memory", END)
    
    return workflow.compile()

# Compile workflow
compiled_workflow = build_workflow()

# ============================================================
# API MODELS
# ============================================================

class TravelQuery(BaseModel):
    query: str = Field(..., description="Travel query")

class TravelResponse(BaseModel):
    response: str
    source: str
    metadata: Dict[str, Any]

# ============================================================
# API ENDPOINTS
# ============================================================

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Memory Travel Assistant API",
        "redis_connected": redis_client is not None,
        "mem0_enabled": mem0 is not None
    }

@app.post("/memory-travel-assistant", response_model=TravelResponse)
async def memory_travel_assistant(
    query_input: TravelQuery,
    user_id: Optional[str] = Header(default="default_user", alias="X-User-ID")
):
    """
    Main endpoint for travel assistant with memory and caching
    
    Headers:
        X-User-ID: Optional user identifier for personalized memory (default: "default_user")
    """
    
    # Handle empty query validation to return 400 instead of 422
    if not query_input.query or not query_input.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    query = query_input.query.strip()
    
    print(f"\n{'='*60}")
    print(f"📨 NEW REQUEST: {query}")
    print(f"👤 USER ID: {user_id}")
    print(f"{'='*60}")
    
    # Generate fingerprint (user-specific)
    fingerprint = generate_fingerprint(query, user_id)
    fingerprint_hit = False
    
    # Check fingerprint cache (exact match for this user)
    fp_result = check_fingerprint_cache(fingerprint)
    if fp_result["hit"]:
        print(f"⚡ [FINGERPRINT HIT] Returning cached response")
        
        # Still retrieve memories for metadata
        memories = []
        if mem0:
            try:
                memories_response = mem0.search(query, user_id=user_id)
                if isinstance(memories_response, dict):
                    results = memories_response.get("results", [])
                    memories = [m.get("memory", "") for m in results if isinstance(m, dict)]
            except:
                pass
        
        return TravelResponse(
            response=fp_result["response"],
            source="exact_fingerprint",
            metadata={
                "fingerprint_hit": True,
                "cache_hit": False,
                "memories_retrieved": memories
            }
        )
    
    # Initialize state
    state = {
        "query": query,
        "user_id": user_id,
        "memories": [],
        "response": "",
        "source": "llm",
        "fingerprint_hit": False,
        "cache_hit": False
    }
    
    # Run LangGraph workflow
    result = compiled_workflow.invoke(state)
    
    # Save to fingerprint cache
    save_fingerprint_cache(fingerprint, result["response"])
    
    print(f"\n✅ REQUEST COMPLETED")
    print(f"{'='*60}\n")
    
    return TravelResponse(
        response=result["response"],
        source=result["source"],
        metadata={
            "fingerprint_hit": fingerprint_hit,
            "cache_hit": False,
            "memories_retrieved": result["memories"]
        }
    )

@app.post("/clear-cache")
async def clear_cache():
    """Clear Redis cache (admin endpoint)"""
    if not redis_client:
        raise HTTPException(status_code=503, detail="Redis not available")
    
    try:
        redis_client.flushdb()
        return {"status": "success", "message": "Cache cleared successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing cache: {e}")

# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    print(f"\n{'='*60}")
    print(f"🚀 Starting Memory Travel Assistant API")
    print(f"📍 Port: {API_PORT}")
    print(f"🔑 Gemini API: {'✅ Configured' if GOOGLE_API_KEY else '❌ Missing'}")
    print(f"🔑 Mem0 API: {'✅ Configured' if MEM0_API_KEY else '❌ Missing'}")
    print(f"💾 Redis: {'✅ Connected' if redis_client else '❌ Not available'}")
    print(f"{'='*60}\n")
    
    uvicorn.run(app, host="0.0.0.0", port=API_PORT)
