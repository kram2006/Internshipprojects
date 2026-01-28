"""
View Redis cache contents
"""
import redis
import json

# Connect to Redis
r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

print("📊 Redis Cache Contents")
print("=" * 60)

# Get all keys
keys = r.keys('*')
print(f"\n📈 Total cached items: {len(keys)}")

if keys:
    print("\n🔑 Cached Queries:")
    for i, key in enumerate(keys[:10], 1):  # Show first 10
        value = r.get(key)
        try:
            data = json.loads(value)
            print(f"\n{i}. Key: {key[:50]}...")
            print(f"   Response: {data.get('response', 'N/A')[:100]}...")
            print(f"   Trace ID: {data.get('trace_id', 'N/A')}")
        except:
            print(f"\n{i}. Key: {key[:50]}...")
            print(f"   Value: {value[:100]}...")
    
    if len(keys) > 10:
        print(f"\n... and {len(keys) - 10} more entries")
else:
    print("\n❌ No cached items found")

print("\n" + "=" * 60)
