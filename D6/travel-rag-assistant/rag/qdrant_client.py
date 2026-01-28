"""
Qdrant vector database client for travel destinations
"""
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance, VectorParams, PointStruct, 
    SparseVectorParams, SparseIndexParams
)
from typing import List, Dict, Any
import uuid
from config import get_settings
from rag.embeddings import get_embedding_generator

class QdrantManager:
    """Manage Qdrant vector database operations"""
    
    def __init__(self):
        """Initialize Qdrant client"""
        settings = get_settings()
        self.client = QdrantClient(
            host=settings.QDRANT_HOST,
            port=settings.QDRANT_PORT
        )
        self.collection_name = settings.QDRANT_COLLECTION_NAME
        self.embedding_generator = get_embedding_generator()
        print(f"✅ Connected to Qdrant at {settings.QDRANT_HOST}:{settings.QDRANT_PORT}")
    
    def create_collection(self, recreate: bool = False):
        """
        Create collection with hybrid search support (dense + sparse vectors)
        
        Args:
            recreate: If True, delete existing collection and create new one
        """
        # Check if collection exists
        collections = self.client.get_collections().collections
        collection_exists = any(c.name == self.collection_name for c in collections)
        
        if collection_exists:
            if recreate:
                print(f"🗑️  Deleting existing collection: {self.collection_name}")
                self.client.delete_collection(self.collection_name)
            else:
                print(f"✅ Collection '{self.collection_name}' already exists")
                return
        
        print(f"🔨 Creating collection: {self.collection_name}")
        
        # Create collection with both dense and sparse vectors
        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config={
                "dense": VectorParams(
                    size=384,  # all-MiniLM-L6-v2 dimension
                    distance=Distance.COSINE
                )
            },
            sparse_vectors_config={
                "sparse": SparseVectorParams(
                    index=SparseIndexParams(
                        on_disk=False
                    )
                )
            }
        )
        print(f"✅ Collection '{self.collection_name}' created with hybrid search support")
    
    def index_documents(self, documents: List[Dict[str, Any]]):
        """
        Index documents with hybrid embeddings
        
        Args:
            documents: List of dicts with 'text', 'title', 'metadata'
        """
        if not documents:
            print("⚠️  No documents to index")
            return
        
        print(f"📥 Indexing {len(documents)} documents...")
        
        # Extract texts
        texts = [doc['text'] for doc in documents]
        
        # Generate embeddings
        dense_embeddings, sparse_embeddings = self.embedding_generator.batch_generate_hybrid(texts)
        
        # Create points
        points = []
        for idx, doc in enumerate(documents):
            point_id = str(uuid.uuid4())
            
            # Convert sparse dict to indices and values lists
            sparse_indices = list(sparse_embeddings[idx].keys())
            sparse_values = list(sparse_embeddings[idx].values())
            
            point = PointStruct(
                id=point_id,
                vector={
                    "dense": dense_embeddings[idx],
                    "sparse": {
                        "indices": sparse_indices,
                        "values": sparse_values
                    }
                },
                payload={
                    "text": doc['text'],
                    "title": doc.get('title', ''),
                    "source": doc.get('source', ''),
                    **doc.get('metadata', {})
                }
            )
            points.append(point)
        
        # Upload to Qdrant
        self.client.upsert(
            collection_name=self.collection_name,
            points=points
        )
        
        print(f"✅ Successfully indexed {len(points)} documents")
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Get collection statistics"""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                "name": self.collection_name,
                "points_count": info.points_count,
                "status": info.status,
                "vectors_config": info.config.params.vectors,
            }
        except Exception as e:
            return {"error": str(e)}
    
    def delete_collection(self):
        """Delete the collection"""
        self.client.delete_collection(self.collection_name)
        print(f"🗑️  Collection '{self.collection_name}' deleted")


# Singleton instance
_qdrant_manager = None

def get_qdrant_manager() -> QdrantManager:
    """Get or create singleton Qdrant manager"""
    global _qdrant_manager
    if _qdrant_manager is None:
        _qdrant_manager = QdrantManager()
    return _qdrant_manager
