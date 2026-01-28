"""
RAG pipeline combining retrieval and generation with Gemini
"""
from typing import List, Dict, Any, Optional
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema.runnable import RunnablePassthrough
from langchain.schema.output_parser import StrOutputParser
from config import get_settings
from rag.hybrid_search import get_hybrid_search_engine
from monitoring.langfuse_tracing import get_langfuse_tracer

class RAGPipeline:
    """RAG pipeline for travel assistant"""
    
    def __init__(self):
        """Initialize RAG pipeline"""
        settings = get_settings()
        
        # Initialize LLM
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash-lite",
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=0.7,
            max_output_tokens=500
        )
        
        # Initialize search engine
        self.search_engine = get_hybrid_search_engine()
        
        # Initialize tracer
        self.tracer = get_langfuse_tracer()
        
        # Create prompt template
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a knowledgeable travel assistant. Use the provided context to answer the user's travel questions accurately and helpfully.

Context:
{context}

If the context doesn't contain relevant information, say so and provide general travel advice based on your knowledge.
Be concise, friendly, and specific. Mention destinations, attractions, or tips from the context when relevant."""),
            ("user", "{query}")
        ])
        
        print("✅ RAG pipeline initialized with Gemini 2.0 Flash")
    
    def retrieve(self, query: str, top_k: int = None) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents
        
        Args:
            query: User query
            top_k: Number of documents to retrieve
            
        Returns:
            List of retrieved documents
        """
        results = self.search_engine.search(query, top_k)
        print(f"📚 Retrieved {len(results)} documents")
        return results
    
    def format_context(self, documents: List[Dict[str, Any]]) -> str:
        """
        Format retrieved documents into context string
        
        Args:
            documents: List of retrieved documents
            
        Returns:
            Formatted context string
        """
        if not documents:
            return "No relevant information found."
        
        context_parts = []
        for i, doc in enumerate(documents, 1):
            context_parts.append(
                f"[Source {i}: {doc['title']}]\n{doc['text']}\n"
            )
        
        return "\n".join(context_parts)
    
    def generate(self, query: str, context: str, 
                session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate response using LLM with context
        
        Args:
            query: User query
            context: Retrieved context
            session_id: Optional session ID for tracing
            
        Returns:
            Generated response with metadata
        """
        # Get callback handler for tracing
        callback_handler = self.tracer.get_callback_handler(session_id=session_id)
        
        # Create chain
        chain = (
            {"context": lambda x: context, "query": RunnablePassthrough()}
            | self.prompt
            | self.llm
            | StrOutputParser()
        )
        
        # Generate response with or without callbacks
        if callback_handler:
            response = chain.invoke(query, config={"callbacks": [callback_handler]})
            # Flush traces immediately after generation
            self.tracer.flush()
            print("📤 Flushed traces to LangFuse")
        else:
            response = chain.invoke(query)
        
        # Get trace ID
        trace_id = self.tracer.get_trace_id()
        
        return {
            "response": response,
            "trace_id": trace_id
        }
    
    def run(self, query: str, session_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Run complete RAG pipeline
        
        Args:
            query: User query
            session_id: Optional session ID
            
        Returns:
            Complete response with metadata
        """
        print(f"\n🔍 Processing query: '{query}'")
        
        # Retrieve
        documents = self.retrieve(query)
        
        # Format context
        context = self.format_context(documents)
        
        # Generate
        result = self.generate(query, context, session_id)
        
        # Combine results
        return {
            "response": result["response"],
            "source": "rag",
            "retrieved_documents": documents,
            "trace_id": result["trace_id"],
            "num_retrieved": len(documents)
        }


# Singleton instance
_rag_pipeline = None

def get_rag_pipeline() -> RAGPipeline:
    """Get or create singleton RAG pipeline"""
    global _rag_pipeline
    if _rag_pipeline is None:
        _rag_pipeline = RAGPipeline()
    return _rag_pipeline
