"""
Load documents and index them in Qdrant
"""
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import get_settings
from rag.qdrant_client import get_qdrant_manager
from rag.embeddings import get_embedding_generator
from langchain.text_splitter import RecursiveCharacterTextSplitter

def load_documents_from_folder(folder_path: str):
    """Load all text documents from folder"""
    documents = []
    folder = Path(folder_path)
    
    if not folder.exists():
        print(f"❌ Folder not found: {folder_path}")
        return documents
    
    print(f"📂 Loading documents from: {folder_path}")
    
    for file_path in folder.glob("*.txt"):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
                # Extract title from filename
                title = file_path.stem.replace('_', ' ').title()
                
                documents.append({
                    "text": content,
                    "title": title,
                    "source": str(file_path),
                    "metadata": {
                        "filename": file_path.name,
                        "destination": title
                    }
                })
                print(f"  ✅ Loaded: {file_path.name}")
        except Exception as e:
            print(f"  ❌ Error loading {file_path.name}: {e}")
    
    print(f"📊 Total documents loaded: {len(documents)}")
    return documents

def chunk_documents(documents, chunk_size=500, chunk_overlap=50):
    """Split documents into smaller chunks"""
    print(f"✂️  Chunking documents (size={chunk_size}, overlap={chunk_overlap})...")
    
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    
    chunked_docs = []
    for doc in documents:
        chunks = text_splitter.split_text(doc['text'])
        
        for i, chunk in enumerate(chunks):
            chunked_docs.append({
                "text": chunk,
                "title": doc['title'],
                "source": doc['source'],
                "metadata": {
                    **doc.get('metadata', {}),
                    "chunk_id": i,
                    "total_chunks": len(chunks)
                }
            })
    
    print(f"📊 Created {len(chunked_docs)} chunks from {len(documents)} documents")
    return chunked_docs

def main():
    """Main indexing function"""
    settings = get_settings()
    
    print("🚀 Starting Document Indexing Pipeline")
    print("=" * 60)
    
    # Initialize components
    embedding_gen = get_embedding_generator()
    qdrant_manager = get_qdrant_manager()
    
    # Create collection (recreate if exists)
    qdrant_manager.create_collection(recreate=True)
    
    # Load documents
    documents = load_documents_from_folder(settings.RAG_FOLDER)
    
    if not documents:
        print("❌ No documents found to index!")
        return
    
    # Chunk documents
    chunked_docs = chunk_documents(
        documents,
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP
    )
    
    # Index in Qdrant
    qdrant_manager.index_documents(chunked_docs)
    
    # Show collection info
    info = qdrant_manager.get_collection_info()
    print("\n📊 Collection Info:")
    print(f"  Name: {info.get('name')}")
    print(f"  Points: {info.get('points_count')}")
    print(f"  Status: {info.get('status')}")
    
    print("\n✨ Indexing complete!")

if __name__ == "__main__":
    main()
