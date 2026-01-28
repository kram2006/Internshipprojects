"""
RAG Pipeline
Combines retrieval with Gemini generation
"""

import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import os
from dotenv import load_dotenv
import google.generativeai as genai
from src.retriever import HybridRetriever
from typing import List, Dict, Optional

load_dotenv()

# Configure Gemini
genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))

class RAGPipeline:
    """
    Retrieval-Augmented Generation Pipeline
    """
    
    def __init__(self, retriever: HybridRetriever, model_name: str = "gemini-2.5-flash"):
        self.retriever = retriever
        self.model = genai.GenerativeModel(model_name)
        print(f"✅ RAG Pipeline initialized with {model_name}")
    
    def format_context(self, documents: List[Dict]) -> str:
        """
        Format retrieved documents into context string
        
        Args:
            documents: List of retrieved documents
        
        Returns:
            Formatted context string
        """
        context_parts = []
        
        for i, doc in enumerate(documents, 1):
            context_parts.append(
                f"Document {i} [{doc['country']} - {doc['category'].upper()}]:\n"
                f"{doc['text']}\n"
            )
        
        return "\n".join(context_parts)
    
    def build_prompt(self, query: str, context: str) -> str:
        """
        Build prompt for Gemini
        
        Args:
            query: User query
            context: Retrieved context
        
        Returns:
            Complete prompt
        """
        prompt = f"""You are a helpful travel assistant. Answer the user's question using the provided context documents.

CONTEXT DOCUMENTS:
{context}

USER QUESTION:
{query}

INSTRUCTIONS:
1. Answer based ONLY on the provided context
2. Be specific and cite which country/category the information comes from
3. If the context doesn't contain the answer, say "I don't have specific information about that in my knowledge base."
4. Keep the answer concise (2-3 paragraphs maximum)
5. Use a friendly, helpful tone

ANSWER:"""
        
        return prompt
    
    def generate(
        self,
        query: str,
        top_k: int = 3,
        country: Optional[str] = None,
        category: Optional[str] = None,
        temperature: float = 0.3
    ) -> Dict:
        """
        Complete RAG pipeline: retrieve + generate
        
        Args:
            query: User query
            top_k: Number of documents to retrieve
            country: Optional country filter
            category: Optional category filter
            temperature: Generation temperature (0.0-1.0)
        
        Returns:
            Dict with answer and metadata
        """
        # Step 1: Retrieve relevant documents
        print(f"🔍 Retrieving top {top_k} documents...")
        retrieved_docs = self.retriever.search(
            query=query,
            top_k=top_k,
            country=country,
            category=category,
            use_hybrid=True
        )
        
        if not retrieved_docs:
            return {
                "answer": "I couldn't find relevant information in my knowledge base.",
                "sources": [],
                "query": query
            }
        
        print(f"✅ Retrieved {len(retrieved_docs)} documents")
        
        # Step 2: Format context
        context = self.format_context(retrieved_docs)
        
        # Step 3: Build prompt
        prompt = self.build_prompt(query, context)
        
        # Step 4: Generate with Gemini
        print("🤖 Generating answer with Gemini...")
        
        generation_config = genai.GenerationConfig(
            temperature=temperature,
            max_output_tokens=500,
        )
        
        response = self.model.generate_content(
            prompt,
            generation_config=generation_config
        )
        
        answer = response.text.strip()
        
        print("✅ Answer generated")
        
        # Step 5: Format response
        return {
            "answer": answer,
            "sources": [
                {
                    "country": doc["country"],
                    "category": doc["category"],
                    "title": doc["title"],
                    "score": doc["hybrid_score"]
                }
                for doc in retrieved_docs
            ],
            "query": query,
            "num_sources": len(retrieved_docs)
        }

# For testing
if __name__ == "__main__":
    from src.qdrant_setup import setup_qdrant
    
    print("\n" + "="*60)
    print("  RAG PIPELINE TEST")
    print("="*60 + "\n")
    
    # Setup
    client = setup_qdrant()
    retriever = HybridRetriever(client)
    rag = RAGPipeline(retriever)
    
    # Test queries
    test_queries = [
        "What documents do I need for a Japan tourist visa as an Indian?",
        "What should I know about cultural etiquette in Thailand?",
        "Are there any strict laws in Singapore I should be aware of?",
    ]
    
    for query in test_queries:
        print(f"\n{'='*60}")
        print(f"❓ QUERY: {query}")
        print('='*60)
        
        result = rag.generate(query, top_k=3)
        
        print(f"\n💬 ANSWER:\n{result['answer']}\n")
        print(f"📚 SOURCES ({result['num_sources']}):")
        for i, source in enumerate(result['sources'], 1):
            print(f"   {i}. [{source['country']}] {source['category']} "
                  f"(score: {source['score']:.3f})")
        print()
    
    print("="*60)
    print("✅ RAG Pipeline Test Complete!")
    print("="*60 + "\n")
