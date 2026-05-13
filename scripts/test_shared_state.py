import time
from reliability_lab.cache import SharedRedisCache

def test_shared_state():
    url = "redis://localhost:6379/0"
    cache1 = SharedRedisCache(url, 300, 0.95)
    cache2 = SharedRedisCache(url, 300, 0.95)
    
    cache1.flush()
    
    query = "What is the capital of France?"
    response = "Paris"
    
    print(f"Cache 1: Setting '{query}' -> '{response}'")
    cache1.set(query, response)
    
    time.sleep(0.1)  # Brief wait for Redis
    
    print(f"Cache 2: Getting '{query}'")
    val, score = cache2.get(query)
    
    if val == response:
        print(f"SUCCESS: Cache 2 saw the data from Cache 1. Value: {val}, Score: {score}")
    else:
        print(f"FAILURE: Cache 2 did NOT see the data. Got: {val}")

if __name__ == "__main__":
    test_shared_state()
