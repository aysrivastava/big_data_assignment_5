def connect(self):
    try:
        self.redis = redis.Redis(
            host='redis-13664.crce182.ap-south-1-1.ec2.redns.redis-cloud.com',
            port=13664,
            decode_responses=True
            # No password needed
        )
        self.redis.ping()
        print("Successfully connected to Redis Cloud.")
        return True
    except Exception as e:
        print(f"Failed to connect to Redis Cloud: {e}")
        return False