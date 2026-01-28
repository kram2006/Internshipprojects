"""
Clear Redis cache
"""
import redis

# Connect to Redis
r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

# Clear all keys
r.flushall()

print("✅ Redis cache cleared!")
print(f"📊 Keys remaining: {r.dbsize()}")
