"""
Hybrid Retriever
Combines semantic search (vector) with keyword search (BM25)
"""

import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue
from src.embeddings import get_embedding_model
from typing import List, Dict, Optional
import re

COLLECTION_NAME = "travel_docs"

class HybridRetriever:
    """
    Hybrid search combining:
    1. Semantic search (vector similarity)
    2. Keyword filtering (metadata filters)
    3. BM25-style keyword boosting
    """
    
    def __init__(self, client: QdrantClient):
        self.client = client
        self.embedding_model = get_embedding_model()
    
    def semantic_search(
        self,
        query: str,
        limit: int = 5,
        country_filter: Optional[str] = None,
        category_filter: Optional[str] = None
    ) -> List[Dict]:
        """
        Pure semantic search using vector similarity
        
        Args:
            query: Search query
            limit: Number of results
            country_filter: Filter by country name
            category_filter: Filter by category (visa, laws, culture, tips)
        
        Returns:
            List of search results with scores
        """
        # Generate query embedding
        query_vector = self.embedding_model.encode(query).tolist()
        
        # Build filters
        filter_conditions = []
        
        if country_filter:
            filter_conditions.append(
                FieldCondition(
                    key="country",
                    match=MatchValue(value=country_filter)
                )
            )
        
        if category_filter:
            filter_conditions.append(
                FieldCondition(
                    key="category",
                    match=MatchValue(value=category_filter)
                )
            )
        
        query_filter = Filter(must=filter_conditions) if filter_conditions else None
        
        # Search
        results = self.client.search(
            collection_name=COLLECTION_NAME,
            query_vector=query_vector,
            query_filter=query_filter,
            limit=limit
        )
        
        return [
            {
                "doc_id": hit.payload["doc_id"],
                "country": hit.payload["country"],
                "category": hit.payload["category"],
                "title": hit.payload["title"],
                "text": hit.payload["text"],
                "score": hit.score,
                "metadata": hit.payload.get("metadata", {})
            }
            for hit in results
        ]
    
    def keyword_boost(self, text: str, query: str) -> float:
        """
        Simple BM25-style keyword matching boost
        
        Args:
            text: Document text
            query: Search query
        
        Returns:
            Boost score (0.0 to 1.0)
        """
        # Tokenize and lowercase
        query_tokens = set(re.findall(r'\w+', query.lower()))
        text_tokens = re.findall(r'\w+', text.lower())
        
        # Count matches
        matches = sum(1 for token in text_tokens if token in query_tokens)
        
        # Normalize by query length
        if len(query_tokens) == 0:
            return 0.0
        
        return min(matches / len(query_tokens), 1.0)
    
    def hybrid_search(
        self,
        query: str,
        limit: int = 5,
        country_filter: Optional[str] = None,
        category_filter: Optional[str] = None,
        alpha: float = 0.7  # Weight for semantic vs keyword (0.7 = 70% semantic, 30% keyword)
    ) -> List[Dict]:
        """
        Hybrid search combining semantic and keyword matching
        
        Args:
            query: Search query
            limit: Number of results
            country_filter: Filter by country
            category_filter: Filter by category
            alpha: Weight for semantic score (1-alpha for keyword score)
        
        Returns:
            Reranked search results
        """
        # Get semantic search results (fetch more for reranking)
        semantic_results = self.semantic_search(
            query=query,
            limit=limit * 2,  # Fetch 2x for better reranking
            country_filter=country_filter,
            category_filter=category_filter
        )
        
        # Calculate hybrid scores
        for result in semantic_results:
            semantic_score = result["score"]
            keyword_score = self.keyword_boost(result["text"], query)
            
            # Hybrid score: weighted combination
            hybrid_score = alpha * semantic_score + (1 - alpha) * keyword_score
            
            result["semantic_score"] = semantic_score
            result["keyword_score"] = keyword_score
            result["hybrid_score"] = hybrid_score
        
        # Rerank by hybrid score
        semantic_results.sort(key=lambda x: x["hybrid_score"], reverse=True)
        
        # Return top results
        return semantic_results[:limit]
    
    def search(
        self,
        query: str,
        top_k: int = 3,
        country: Optional[str] = None,
        category: Optional[str] = None,
        use_hybrid: bool = True
    ) -> List[Dict]:
        """
        Main search interface
        
        Args:
            query: User query
            top_k: Number of documents to retrieve
            country: Optional country filter
            category: Optional category filter
            use_hybrid: Use hybrid search (True) or pure semantic (False)
        
        Returns:
            List of retrieved documents
        """
        if use_hybrid:
            return self.hybrid_search(
                query=query,
                limit=top_k,
                country_filter=country,
                category_filter=category
            )
        else:
            return self.semantic_search(
                query=query,
                limit=top_k,
                country_filter=country,
                category_filter=category
            )

# For testing
if __name__ == "__main__":
    from src.qdrant_setup import setup_qdrant
    
    print("\n" + "="*60)
    print("  HYBRID RETRIEVER TEST")
    print("="*60 + "\n")
    
    # Setup Qdrant
    client = setup_qdrant()
    
    # Create retriever
    retriever = HybridRetriever(client)
    
    # Test queries
    test_queries = [
        "What are the visa requirements for Japan?",
        "Tell me about cultural etiquette in Thailand",
        "What are the laws about alcohol in UAE?",
    ]
    
    for query in test_queries:
        print(f"\n🔍 Query: {query}")
        print("-" * 60)
        
        results = retriever.search(query, top_k=2, use_hybrid=True)
        
        for i, result in enumerate(results, 1):
            print(f"\n{i}. [{result['country']}] {result['category'].upper()}")
            print(f"   Title: {result['title']}")
            print(f"   Scores: Semantic={result['semantic_score']:.3f}, "
                  f"Keyword={result['keyword_score']:.3f}, "
                  f"Hybrid={result['hybrid_score']:.3f}")
            print(f"   Text: {result['text'][:150]}...")
    
    print("\n" + "="*60)
    print("✅ Hybrid Retriever Test Complete!")
    print("="*60 + "\n")
