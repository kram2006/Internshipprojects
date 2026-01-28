"""
LangGraph Workflow
Orchestrates RAG pipeline with state management
"""

import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from typing import TypedDict, Annotated, List, Dict, Optional
from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, AIMessage
from src.rag_pipeline import RAGPipeline
from src.retriever import HybridRetriever
import operator

# State definition
class GraphState(TypedDict):
    """
    Graph state for RAG workflow
    """
    query: str  # User query
    country: Optional[str]  # Country filter
    category: Optional[str]  # Category filter
    top_k: int  # Number of documents to retrieve
    retrieved_docs: List[Dict]  # Retrieved documents
    context: str  # Formatted context
    answer: str  # Final answer
    sources: List[Dict]  # Source metadata
    messages: Annotated[List, operator.add]  # Conversation history

class RAGGraph:
    """
    LangGraph workflow for RAG pipeline
    """
    
    def __init__(self, rag_pipeline: RAGPipeline):
        self.rag_pipeline = rag_pipeline
        self.workflow = self._build_graph()
    
    def _build_graph(self):
        """
        Build LangGraph workflow
        """
        # Create state graph
        workflow = StateGraph(GraphState)
        
        # Add nodes
        workflow.add_node("retrieve", self.retrieve_documents)
        workflow.add_node("format_context", self.format_context)
        workflow.add_node("generate", self.generate_answer)
        
        # Define edges
        workflow.set_entry_point("retrieve")
        workflow.add_edge("retrieve", "format_context")
        workflow.add_edge("format_context", "generate")
        workflow.add_edge("generate", END)
        
        return workflow.compile()
    
    def retrieve_documents(self, state: GraphState) -> GraphState:
        """
        Node 1: Retrieve relevant documents
        """
        print(f"📍 Node: RETRIEVE")
        
        retrieved_docs = self.rag_pipeline.retriever.search(
            query=state["query"],
            top_k=state.get("top_k", 3),
            country=state.get("country"),
            category=state.get("category"),
            use_hybrid=True
        )
        
        state["retrieved_docs"] = retrieved_docs
        state["messages"].append(
            HumanMessage(content=f"Retrieved {len(retrieved_docs)} documents")
        )
        
        print(f"   ✅ Retrieved {len(retrieved_docs)} documents")
        return state
    
    def format_context(self, state: GraphState) -> GraphState:
        """
        Node 2: Format retrieved documents into context
        """
        print(f"📍 Node: FORMAT_CONTEXT")
        
        context = self.rag_pipeline.format_context(state["retrieved_docs"])
        state["context"] = context
        
        print(f"   ✅ Context formatted ({len(context)} chars)")
        return state
    
    def generate_answer(self, state: GraphState) -> GraphState:
        """
        Node 3: Generate answer using Gemini
        """
        print(f"📍 Node: GENERATE")
        
        # Build prompt
        prompt = self.rag_pipeline.build_prompt(
            query=state["query"],
            context=state["context"]
        )
        
        # Generate with Gemini
        import google.generativeai as genai
        
        generation_config = genai.GenerationConfig(
            temperature=0.3,
            max_output_tokens=500,
        )
        
        response = self.rag_pipeline.model.generate_content(
            prompt,
            generation_config=generation_config
        )
        
        answer = response.text.strip()
        
        # Extract sources
        sources = [
            {
                "country": doc["country"],
                "category": doc["category"],
                "title": doc["title"],
                "score": doc.get("hybrid_score", doc.get("score", 0))
            }
            for doc in state["retrieved_docs"]
        ]
        
        state["answer"] = answer
        state["sources"] = sources
        state["messages"].append(AIMessage(content=answer))
        
        print(f"   ✅ Answer generated ({len(answer)} chars)")
        return state
    
    def invoke(
            self,
            query: str,
            country: Optional[str] = None,
            category: Optional[str] = None,
            top_k: int = 3
            ) -> Dict:
        """
        Run the complete workflow
        
        Args:
        query: User query
        country: Optional country filter
        category: Optional category filter
        top_k: Number of documents to retrieve
        
        Returns:
        Final state with answer and sources
        """
        initial_state = {
            "query": query,
            "country": country,
            "category": category,
            "top_k": top_k,
            "retrieved_docs": [],
            "context": "",
            "answer": "",
            "sources": [],
            "messages": []
            }
        print(f"\n🔄 Starting LangGraph workflow...")
        final_state = self.workflow.invoke(initial_state)
        print(f"✅ Workflow complete\n")
        
        
        return {
        "answer": final_state["answer"],
        "sources": final_state["sources"],
        "retrieved_docs": final_state["retrieved_docs"],  # ADD THIS LINE
        "query": final_state["query"],
        "num_sources": len(final_state["sources"])
    }


# For testing
if __name__ == "__main__":
    from src.qdrant_setup import setup_qdrant
    
    print("\n" + "="*60)
    print("  LANGGRAPH WORKFLOW TEST")
    print("="*60 + "\n")
    
    # Setup
    client = setup_qdrant()
    retriever = HybridRetriever(client)
    rag_pipeline = RAGPipeline(retriever, model_name="gemini-2.5-flash")
    
    # Create graph
    graph = RAGGraph(rag_pipeline)
    
    # Test query
    query = "What are the visa requirements for visiting France from India?"
    
    print(f"❓ QUERY: {query}\n")
    
    result = graph.invoke(
        query=query,
        top_k=3
    )
    
    print(f"\n{'='*60}")
    print(f"💬 ANSWER:\n{result['answer']}\n")
    print(f"📚 SOURCES ({result['num_sources']}):")
    for i, source in enumerate(result['sources'], 1):
        print(f"   {i}. [{source['country']}] {source['category']} "
              f"(score: {source['score']:.3f})")
    
    print("\n" + "="*60)
    print("✅ LangGraph Workflow Test Complete!")
    print("="*60 + "\n")
