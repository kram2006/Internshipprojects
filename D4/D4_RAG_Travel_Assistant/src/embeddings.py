"""
Embedding Model Loader
Uses sentence-transformers for local, free embeddings
"""

from sentence_transformers import SentenceTransformer
import numpy as np

class EmbeddingModel:
    """Wrapper for sentence-transformers model"""
    
    def __init__(self, model_name='all-MiniLM-L6-v2'):
        """
        Initialize embedding model
        all-MiniLM-L6-v2: 384 dimensions, fast, good quality
        """
        print(f"📥 Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.dimension = 384  # all-MiniLM-L6-v2 dimension
        print(f"✅ Embedding model loaded (dimension: {self.dimension})")
    
    def encode(self, text):
        """
        Convert text to vector embedding
        
        Args:
            text: String or list of strings
        
        Returns:
            numpy array of embeddings
        """
        if isinstance(text, str):
            return self.model.encode(text, convert_to_numpy=True)
        elif isinstance(text, list):
            return self.model.encode(text, convert_to_numpy=True)
        else:
            raise ValueError("Input must be string or list of strings")
    
    def encode_batch(self, texts, batch_size=32):
        """
        Encode multiple texts efficiently
        
        Args:
            texts: List of strings
            batch_size: Batch size for encoding
        
        Returns:
            numpy array of embeddings
        """
        return self.model.encode(
            texts,
            batch_size=batch_size,
            convert_to_numpy=True,
            show_progress_bar=True
        )

# Global instance (singleton pattern)
_embedding_model = None

def get_embedding_model():
    """Get or create embedding model instance"""
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = EmbeddingModel()
    return _embedding_model
