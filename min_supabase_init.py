import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

print(f"URL: {url}")
print(f"Key length: {len(key) if key else 0}")

try:
    print("Attempting to create client...")
    supabase = create_client(url, key)
    print("Client created successfully")
except Exception as e:
    print(f"Error creating client: {e}")
