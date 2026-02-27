import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

try:
    supabase = create_client(url, key)
    print("Client created.")
    print("Testing select...")
    res = supabase.table('sakhi_knowledge_hub').select('id').limit(1).execute()
    print(f"Select OK. Count: {len(res.data)}")
except Exception as e:
    print(f"Exception: {e}")
