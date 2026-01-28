"""
Qdrant Vector Database Setup
Initializes Qdrant and loads travel documents
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import json
import os
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from dotenv import load_dotenv
from src.embeddings import get_embedding_model

load_dotenv()

COLLECTION_NAME = "travel_docs"

def initialize_qdrant():
    """
    Initialize Qdrant client (in-memory for development)
    """
    print("🔧 Initializing Qdrant...")
    
    # In-memory database (perfect for development/testing)
    client = QdrantClient(":memory:")
    
    # For persistent storage (optional):
    # client = QdrantClient(path="./qdrant_data")
    
    print("✅ Qdrant client initialized (in-memory mode)")
    return client

def create_collection(client):
    """
    Create Qdrant collection with vector configuration
    """
    print(f"📦 Creating collection: {COLLECTION_NAME}")
    
    embedding_model = get_embedding_model()
    
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(
            size=embedding_model.dimension,  # 384 for all-MiniLM-L6-v2
            distance=Distance.COSINE,  # Cosine similarity
        )
    )
    
    print(f"✅ Collection '{COLLECTION_NAME}' created")

def load_travel_documents():
    """
    Load travel documents from JSON file
    """
    file_path = os.getenv('FILE_PATH', './data/travel_documents.json')
    
    print(f"📂 Loading documents from: {file_path}")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        documents = json.load(f)
    
    print(f"✅ Loaded {len(documents)} documents")
    return documents

def upload_documents(client, documents):
    """
    Upload documents to Qdrant with embeddings
    """
    print(f"⬆️  Uploading {len(documents)} documents to Qdrant...")
    
    embedding_model = get_embedding_model()
    
    # Extract texts for batch encoding
    texts = [doc['text'] for doc in documents]
    
    # Generate embeddings in batch (faster)
    print("🧮 Generating embeddings...")
    embeddings = embedding_model.encode_batch(texts)
    
    # Create points for Qdrant
    points = []
    for idx, (doc, embedding) in enumerate(zip(documents, embeddings)):
        point = PointStruct(
            id=idx + 1,  # Qdrant requires numeric IDs
            vector=embedding.tolist(),
            payload={
                "doc_id": doc['id'],
                "country": doc['country'],
                "category": doc['category'],
                "title": doc['title'],
                "text": doc['text'],
                "metadata": doc.get('metadata', {})
            }
        )
        points.append(point)
    
    # Upload to Qdrant
    client.upsert(
        collection_name=COLLECTION_NAME,
        points=points
    )
    
    print(f"✅ Uploaded {len(points)} documents to Qdrant")

def setup_qdrant():
    """
    Complete Qdrant setup: initialize, create collection, load documents
    """
    print("\n" + "="*60)
    print("  QDRANT SETUP")
    print("="*60 + "\n")
    
    # Initialize client
    client = initialize_qdrant()
    
    # Create collection
    create_collection(client)
    
    # Load documents
    documents = load_travel_documents()
    
    # Upload documents
    upload_documents(client, documents)
    
    print("\n✅ Qdrant setup complete!")
    print(f"📊 Collection: {COLLECTION_NAME}")
    print(f"📄 Documents: {len(documents)}")
    print("="*60 + "\n")
    
    return client

# For testing
if __name__ == "__main__":
    client = setup_qdrant()
    
    # Verify by counting documents
    collection_info = client.get_collection(COLLECTION_NAME)
    print(f"\n✅ Verification: {collection_info.points_count} points in collection")
