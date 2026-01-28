"""
Main Entry Point
Start the Travel RAG Assistant API
"""

import uvicorn
import os
from dotenv import load_dotenv

load_dotenv()

if __name__ == "__main__":
    port = int(os.getenv("API_PORT", 8001))
    
    print("\n" + "="*60)
    print("  🚀 STARTING TRAVEL RAG ASSISTANT API")
    print("="*60)
    print(f"\n  📡 Server: http://localhost:{port}")
    print(f"  📚 Docs: http://localhost:{port}/docs")
    print(f"  🔧 Health: http://localhost:{port}/health\n")
    print("="*60 + "\n")
    
    uvicorn.run(
        "src.api:app",
        host="0.0.0.0",
        port=port,
        reload=False  # Set to True for development
    )
