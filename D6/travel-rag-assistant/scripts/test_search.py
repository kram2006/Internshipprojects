"""
Test hybrid search functionality
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag.hybrid_search import get_hybrid_search_engine

def main():
    print("🔍 Testing Hybrid Search")
    print("=" * 60)
    
    search_engine = get_hybrid_search_engine()
    
    # Test queries
    queries = [
        "I want to visit Tokyo in spring",
        "Best food in Paris",
        "What to do in Dubai?",
        "Historical sites in Rome"
    ]
    
    for query in queries:
        print(f"\n📝 Query: '{query}'")
        results = search_engine.search(query, top_k=3)
        
        for i, result in enumerate(results, 1):
            print(f"\n  Result {i} (score: {result['score']:.4f}):")
            print(f"  Title: {result['title']}")
            print(f"  Text: {result['text'][:200]}...")

if __name__ == "__main__":
    main()
