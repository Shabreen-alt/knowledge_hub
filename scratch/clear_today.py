import os
from dotenv import load_dotenv
from supabase import create_client
from datetime import datetime

load_dotenv()
url = os.getenv('SUPABASE_URL')
key = os.getenv('SUPABASE_KEY')
s = create_client(url, key)
today = datetime.now().strftime('%Y-%m-%d')

print(f"Clearing data for {today}...")

# 1. Clear Articles
try:
    res = s.table('sakhi_knowledge_hub').delete().filter('updated_at', 'gte', today).execute()
    print("Articles cleared.")
except Exception as e:
    print(f"Could not clear articles: {e}")

# 2. Clear Crawl State
try:
    res = s.table('crawl_state').delete().filter('last_processed_at', 'gte', today).execute()
    print("Crawl memory cleared.")
except Exception as e:
    print(f"Could not clear crawl state (Table might not exist): {e}")

print("Ready for fresh fetch.")
