"""
Embedding generation for dense and sparse vectors
"""
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Tuple
import numpy as np
from collections import Counter
import math

class EmbeddingGenerator:
    """Generate dense and sparse embeddings for hybrid search"""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize embedding models
        
        Args:
            model_name: HuggingFace sentence transformer model
        """
        print(f"🔄 Loading embedding model: {model_name}")
        self.dense_model = SentenceTransformer(model_name)
        self.vocab_size = 30522  # BERT vocabulary size
        print("✅ Embedding model loaded successfully")
    
    def generate_dense_embedding(self, text: str) -> List[float]:
        """
        Generate dense vector embedding using sentence transformers
        
        Args:
            text: Input text
            
        Returns:
            Dense vector (384 dimensions for all-MiniLM-L6-v2)
        """
        embedding = self.dense_model.encode(text, convert_to_numpy=True)
        return embedding.tolist()
    
    def generate_sparse_embedding(self, text: str) -> Dict[int, float]:
        """
        Generate sparse vector using BM25-style term frequency
        
        Args:
            text: Input text
            
        Returns:
            Dictionary mapping token indices to weights (TF-IDF style)
        """
        # Simple tokenization (lowercase and split)
        tokens = text.lower().split()
        
        # Count term frequencies
        term_freq = Counter(tokens)
        total_terms = len(tokens)
        
        # Calculate TF scores (normalized)
        sparse_vector = {}
        for term, freq in term_freq.items():
            # Simple hash to index (deterministic)
            idx = hash(term) % self.vocab_size
            
            # TF score (normalized by document length)
            tf_score = freq / total_terms if total_terms > 0 else 0
            
            # Apply BM25-style saturation
            k1 = 1.2
            tf_normalized = (tf_score * (k1 + 1)) / (tf_score + k1)
            
            sparse_vector[idx] = tf_normalized
        
        return sparse_vector
    
    def generate_hybrid_embeddings(self, text: str) -> Tuple[List[float], Dict[int, float]]:
        """
        Generate both dense and sparse embeddings
        
        Args:
            text: Input text
            
        Returns:
            Tuple of (dense_vector, sparse_vector)
        """
        dense = self.generate_dense_embedding(text)
        sparse = self.generate_sparse_embedding(text)
        return dense, sparse
    
    def batch_generate_dense(self, texts: List[str]) -> List[List[float]]:
        """
        Generate dense embeddings for multiple texts efficiently
        
        Args:
            texts: List of input texts
            
        Returns:
            List of dense vectors
        """
        embeddings = self.dense_model.encode(texts, convert_to_numpy=True, show_progress_bar=True)
        return embeddings.tolist()
    
    def batch_generate_sparse(self, texts: List[str]) -> List[Dict[int, float]]:
        """
        Generate sparse embeddings for multiple texts
        
        Args:
            texts: List of input texts
            
        Returns:
            List of sparse vectors
        """
        return [self.generate_sparse_embedding(text) for text in texts]
    
    def batch_generate_hybrid(self, texts: List[str]) -> Tuple[List[List[float]], List[Dict[int, float]]]:
        """
        Generate hybrid embeddings for multiple texts
        
        Args:
            texts: List of input texts
            
        Returns:
            Tuple of (list of dense vectors, list of sparse vectors)
        """
        print(f"📊 Generating embeddings for {len(texts)} documents...")
        dense_embeddings = self.batch_generate_dense(texts)
        sparse_embeddings = self.batch_generate_sparse(texts)
        print("✅ Embeddings generated successfully")
        return dense_embeddings, sparse_embeddings


# Singleton instance
_embedding_generator = None

def get_embedding_generator() -> EmbeddingGenerator:
    """Get or create singleton embedding generator"""
    global _embedding_generator
    if _embedding_generator is None:
        _embedding_generator = EmbeddingGenerator()
    return _embedding_generator
