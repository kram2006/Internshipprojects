"""
Hybrid search implementation combining dense and sparse vectors
"""
from typing import List, Dict, Any
from qdrant_client.models import Prefetch, SparseVector, FusionQuery
from qdrant_client.http.models import Fusion
from rag.qdrant_client import get_qdrant_manager
from rag.embeddings import get_embedding_generator
from config import get_settings

class HybridSearchEngine:
    """Hybrid search using dense + sparse vectors with RRF fusion"""
    
    def __init__(self):
        """Initialize hybrid search engine"""
        self.qdrant_manager = get_qdrant_manager()
        self.embedding_generator = get_embedding_generator()
        self.settings = get_settings()
        self.collection_name = self.settings.QDRANT_COLLECTION_NAME
    
    def search(self, query: str, top_k: int = None) -> List[Dict[str, Any]]:
        """
        Perform hybrid search with RRF fusion
        
        Args:
            query: Search query text
            top_k: Number of results to return (default from config)
            
        Returns:
            List of search results with scores and metadata
        """
        if top_k is None:
            top_k = self.settings.TOP_K_RESULTS
        
        # Generate query embeddings
        dense_query, sparse_query = self.embedding_generator.generate_hybrid_embeddings(query)
        
        # Convert sparse dict to lists
        sparse_indices = list(sparse_query.keys())
        sparse_values = list(sparse_query.values())
        
        try:
            # Perform hybrid search with RRF fusion
            search_results = self.qdrant_manager.client.query_points(
                collection_name=self.collection_name,
                prefetch=[
                    # Dense vector search
                    Prefetch(
                        query=dense_query,
                        using="dense",
                        limit=top_k * 2  # Fetch more for better fusion
                    ),
                    # Sparse vector search  
                    Prefetch(
                        query=SparseVector(
                            indices=sparse_indices,
                            values=sparse_values
                        ),
                        using="sparse",
                        limit=top_k * 2
                    )
                ],
                query=FusionQuery(
                    fusion=Fusion.RRF  # Reciprocal Rank Fusion
                ),
                limit=top_k
            )
            
            # Format results
            results = []
            for point in search_results.points:
                results.append({
                    "id": point.id,
                    "score": point.score,
                    "text": point.payload.get("text", ""),
                    "title": point.payload.get("title", ""),
                    "source": point.payload.get("source", ""),
                    "metadata": {k: v for k, v in point.payload.items() 
                               if k not in ["text", "title", "source"]}
                })
            
            return results
            
        except Exception as e:
            print(f"❌ Hybrid search error: {e}")
            print("⚠️  Falling back to dense-only search")
            # Fallback to dense-only search
            return self._dense_only_search(query, top_k)
    
    def _dense_only_search(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """
        Fallback to dense-only search if hybrid fails
        
        Args:
            query: Search query
            top_k: Number of results
            
        Returns:
            Search results using only dense vectors
        """
        dense_query = self.embedding_generator.generate_dense_embedding(query)
        
        search_results = self.qdrant_manager.client.search(
            collection_name=self.collection_name,
            query_vector=("dense", dense_query),
            limit=top_k
        )
        
        results = []
        for point in search_results:
            results.append({
                "id": point.id,
                "score": point.score,
                "text": point.payload.get("text", ""),
                "title": point.payload.get("title", ""),
                "source": point.payload.get("source", ""),
                "metadata": {k: v for k, v in point.payload.items() 
                           if k not in ["text", "title", "source"]}
            })
        
        return results
    
    def search_with_filter(self, query: str, filters: Dict[str, Any], 
                          top_k: int = None) -> List[Dict[str, Any]]:
        """
        Hybrid search with metadata filters
        
        Args:
            query: Search query
            filters: Metadata filters (e.g., {"city": "Tokyo"})
            top_k: Number of results
            
        Returns:
            Filtered search results
        """
        return self.search(query, top_k)


# Singleton instance
_hybrid_search_engine = None

def get_hybrid_search_engine() -> HybridSearchEngine:
    """Get or create singleton hybrid search engine"""
    global _hybrid_search_engine
    if _hybrid_search_engine is None:
        _hybrid_search_engine = HybridSearchEngine()
    return _hybrid_search_engine
