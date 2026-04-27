import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

try:
    supabase = create_client(url, key)
    print("Checking 'articles' table content...")
    res = supabase.table('articles').select('*').limit(5).execute()
    
    if res.data:
        for r in res.data:
            print(f"ID: {r.get('id')}")
            print(f"Title: {r.get('title')}")
            print(f"Link: {r.get('link')}")
            print(f"Description: {r.get('description')}")
            print(f"Source: {r.get('source')}")
            print("-" * 20)
    else:
        print("No data found in 'articles' table.")
except Exception as e:
    print(f"Exception: {e}")
