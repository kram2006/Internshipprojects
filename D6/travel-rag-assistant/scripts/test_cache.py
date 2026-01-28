"""
Test Redis cache functionality
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cache.redis_cache import get_redis_cache
from cache.semantic_cache import get_semantic_cache

def main():
    print("🧪 Testing Redis Cache")
    print("=" * 60)
    
    # Test fingerprint cache
    redis_cache = get_redis_cache()
    
    test_query = "What to do in Tokyo?"
    test_response = {
        "response": "Tokyo offers many attractions...",
        "source": "llm"
    }
    
    # Set cache
    redis_cache.set(test_query, test_response)
    
    # Get cache
    cached = redis_cache.get(test_query)
    print(f"\n✅ Fingerprint cache works: {cached is not None}")
    
    # Test semantic cache
    print("\n🧪 Testing Semantic Cache")
    semantic_cache = get_semantic_cache()
    
    semantic_cache.set(test_query, test_response)
    
    # Try similar query
    similar_query = "What should I do in Tokyo?"
    result = semantic_cache.get(similar_query)
    
    if result:
        cached_resp, similarity = result
        print(f"✅ Semantic cache works! Similarity: {similarity:.4f}")
    else:
        print("⚠️  No semantic match found (threshold might be too high)")
    
    # Stats
    print("\n📊 Cache Stats:")
    print(f"Fingerprint cache: {redis_cache.get_stats()['total_entries']} entries")
    print(f"Semantic cache: {semantic_cache.get_stats()['total_entries']} entries")

if __name__ == "__main__":
    main()
