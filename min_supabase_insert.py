import os
import time
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

try:
    supabase = create_client(url, key)
    print("Client created.")
    
    timestamp = int(time.time())
    slug = f"debug-test-{timestamp}"
    row = {
        'slug': slug,
        'title': "Simple Debug Insert",
        'summary': "Testing insert.",
        'content': "Testing insert content.",
        'url': f"https://example.com/{timestamp}"
    }
    
    print(f"Testing insert for slug: {slug}...")
    res = supabase.table('sakhi_knowledge_hub').insert(row).execute()
    print(f"Insert OK. Data: {res.data}")
except Exception as e:
    print(f"Exception: {e}")
