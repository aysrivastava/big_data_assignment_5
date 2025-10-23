#!/usr/bin/env python3
import redis

def test_redis_cloud():
    print("Testing Redis Cloud connection with authentication...")
    
    try:
        r = redis.Redis(
            host='redis-13664.crce182.ap-south-1-1.ec2.redns.redis-cloud.com',
            port=13664,
            username='default',
            password='97ctVkvI7rINjhwAVghF9rxGeKUm0S6e',
            decode_responses=True,
            socket_connect_timeout=10
        )
        
        # Test ping
        result = r.ping()
        print(f"✅ SUCCESS! Redis Cloud connection working. Ping: {result}")
        
        # Test basic operations
        r.set('test_key', 'hello_world')
        value = r.get('test_key')
        print(f"✅ Basic operations working. Got value: {value}")
        
        return True
        
    except Exception as e:
        print(f"❌ FAILED: {e}")
        return False

if __name__ == "__main__":
    test_redis_cloud()