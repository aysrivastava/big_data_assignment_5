import csv
import redis
from traceback import print_stack
import re

class Redis_Client():
    def __init__(self):
        self.redis = None

    def connect(self):
        try:
            self.redis = redis.Redis(
                host='redis-13664.crce182.ap-south-1-1.ec2.redns.redis-cloud.com',
                port=13664,
                username='default',
                password='97ctVkvI7rINjhwAVghF9rxGeKUm0S6e',
                decode_responses=True,
                socket_connect_timeout=10,
                socket_timeout=10
            )
            self.redis.ping()
            print("Connected to Redis")
            return True
        except Exception as e:
            print(f"Connection failed: {e}")
            return False

    def delete_all(self):
        try:
            self.redis.flushdb()
            print("Database cleared")
            return True
        except Exception as e:
            print(f"Delete failed: {e}")
            return False

    def parse_user_line(self, line):
        line = line.strip().replace('"', '')
        parts = line.split()
        user_data = {}
        current_key = None
        
        i = 0
        while i < len(parts):
            part = parts[i]
            if part.startswith('user:'):
                user_id = part.split(':')[1]
                user_data['usr'] = f"user:{user_id}"
            elif current_key is None:
                current_key = part
            else:
                user_data[current_key] = part
                current_key = None
            i += 1
        return user_data

    def load_users(self, file):
        result = 0
        try:
            with open(file, 'r') as f:
                pipe = self.redis.pipeline()
                for line in f:
                    if line.strip():
                        user_data = self.parse_user_line(line)
                        if 'usr' in user_data:
                            key = user_data['usr']
                            mapping = {
                                'usr': user_data['usr'],
                                'first_name': user_data.get('first_name', ''),
                                'last_name': user_data.get('last_name', ''),
                                'email': user_data.get('email', ''),
                                'gender': user_data.get('gender', ''),
                                'country': user_data.get('country', ''),
                                'city': user_data.get('city', ''),
                                'longitude': user_data.get('longitude', '0'),
                                'latitude': user_data.get('latitude', '0')
                            }
                            pipe.hset(key, mapping=mapping)
                            result += 1
                pipe.execute()
            print(f"Users loaded: {result} records")
            return result
        except Exception as e:
            print(f"Error loading users: {e}")
            return 0

    def load_scores(self, file):
        try:
            pipe = self.redis.pipeline()
            result = 0
            
            # DEBUG: Count entries per leaderboard
            leaderboard_counts = {}
            
            with open(file, 'r') as f:
                reader = csv.reader(f)
                header = next(reader)
                # print(f"DEBUG: CSV Header: {header}")
                
                for row_num, row in enumerate(reader, 2):
                    if len(row) >= 3:
                        user_full_id = row[0].replace('"', '')
                        score = row[1]
                        leaderboard = row[2]
                        
                        # Track counts
                        if leaderboard not in leaderboard_counts:
                            leaderboard_counts[leaderboard] = 0
                        leaderboard_counts[leaderboard] += 1
                        
                        try:
                            score_float = float(score)
                            key = f"leaderboard:{leaderboard}"
                            pipe.zadd(key, {user_full_id: score_float})
                            result += 1
                            
                            # DEBUG: Print first few entries for leaderboard:2
                            # if leaderboard == "2" and leaderboard_counts[leaderboard] <= 5:
                            #     print(f"DEBUG: Loading leaderboard:2 - {user_full_id} - Score: {score_float}")
                                
                        except ValueError:
                            continue
            
            pipe.execute()
            print(f"Scores loaded: {result} records")
            print(f"DEBUG: Leaderboard distribution: {leaderboard_counts}")
            return result
        except Exception as e:
            print(f"Error loading scores: {e}")
            return 0

    def query1(self, user_key):
        print("\n\nQUERY 1: All attributes of user\n")
        try:
            result = self.redis.hgetall(user_key)
            print(f"User {user_key}: {result}")
            return result
        except Exception as e:
            print(f"Query 1 error: {e}")
            return None

    def query2(self, user_key):
        print("\n\nQUERY 2: User coordinates\n")
        try:
            longitude = self.redis.hget(user_key, 'longitude')
            latitude = self.redis.hget(user_key, 'latitude')
            coordinates = {'longitude': longitude, 'latitude': latitude}
            print(f"User {user_key} coordinates: {coordinates}")
            return coordinates
        except Exception as e:
            print(f"Query 2 error: {e}")
            return None

    def query3(self):
        print("\n\nQUERY 3: Users with IDs not starting with odd numbers\n")
        try:
            cursor = 1280
            results = []
            pattern = "user:*"
            
            while True:
                cursor, keys = self.redis.scan(cursor=cursor, match=pattern, count=100)
                for key in keys:
                    user_id_num = key.split(":")[1]
                    if user_id_num and user_id_num.isdigit():
                        first_digit = int(user_id_num[0])
                        if first_digit % 2 == 0:
                            last_name = self.redis.hget(key, 'last_name')
                            results.append((key, last_name))
                if cursor == 0:
                    break
            
            print(f"Found {len(results)} users:")
            # Create comma-separated values in the format "user:id - LastName"
            formatted_results = [f"{user_key} - {last_name}" for user_key, last_name in results]
            print(', '.join(formatted_results))
            
            return results
        except Exception as e:
            print(f"Query 3 error: {e}")
            return []

    def query4(self):
        print("\n\nQUERY 4: Females in China/Russia with latitude 40-46\n")
        try:
            pattern = "user:*"
            cursor = 0
            filtered_users = []
            
            while True:
                cursor, keys = self.redis.scan(cursor=cursor, match=pattern, count=100)
                pipe = self.redis.pipeline()
                for key in keys:
                    pipe.hmget(key, ['gender', 'country', 'latitude', 'first_name', 'last_name'])
                user_data_list = pipe.execute()
                
                for i, data in enumerate(user_data_list):
                    if all(data):
                        gender, country, latitude, first_name, last_name = data
                        try:
                            lat_float = float(latitude)
                            if (gender.lower() == 'female' and 
                                country.lower() in ['china', 'russia'] and 
                                40 <= lat_float <= 46):
                                filtered_users.append({
                                    'user_key': keys[i],
                                    'first_name': first_name,
                                    'last_name': last_name,
                                    'country': country,
                                    'latitude': latitude
                                })
                        except (ValueError, TypeError):
                            continue
                if cursor == 0:
                    break
            
            print(f"Found {len(filtered_users)} users:")
            # Create comma-separated values in the format "user:id: FirstName LastName - Country (lat: latitude)"
            formatted_results = [f"{user['user_key']}: {user['first_name']} {user['last_name']} - {user['country']} (lat: {user['latitude']})" for user in filtered_users]
            print(', '.join(formatted_results))
            
            return filtered_users
        except Exception as e:
            print(f"Query 4 error: {e}")
            return []

    def query5(self):
        print("\n\nQUERY 5: Top 10 players in leaderboard:2\n")
        try:
            leaderboard_key = "leaderboard:2"
            
            # DEBUG: Show all entries in leaderboard:2
            all_entries = self.redis.zrevrange(leaderboard_key, 0, -1, withscores=True)

            
            # Get top 10 users from leaderboard:2
            top_users = self.redis.zrevrange(leaderboard_key, 0, 9, withscores=True)
            
            email_ids = []
            print("Top 10 players in leaderboard:2:")
            for rank, (user_key, score) in enumerate(top_users, 1):
                email = self.redis.hget(user_key, 'email')
                if email:
                    email_ids.append(email)
                    print(f"{rank}. {user_key} - Score: {score} - Email: {email}")
                else:
                    print(f"{rank}. {user_key} - Score: {score} - Email: NOT FOUND")
            
            print(f"\nEmail IDs: {email_ids}\n")
            return email_ids
        except Exception as e:
            print(f"Query 5 error: {e}")
            return []

if __name__ == "__main__":
    rs = Redis_Client()
    
    if rs.connect():
        users_file = "/Users/ayushsrivastav/Downloads/MTECH_Docs/Trimester 3/Big Data/Assignment 5/Assig-5/users.txt"
        scores_file = "/Users/ayushsrivastav/Downloads/MTECH_Docs/Trimester 3/Big Data/Assignment 5/Assig-5/userscores.csv"
        
        # Clear and load data
        rs.delete_all()
        rs.load_users(users_file)
        rs.load_scores(scores_file)
        
        # Execute queries
        rs.query1("user:32")
        rs.query2("user:32")
        rs.query3()
        rs.query4()
        rs.query5()