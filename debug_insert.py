import os
import time
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

if not url or not key:
    print("❌ Critical: Missing Credentials")
    exit(1)

supabase: Client = create_client(url, key)

# Dummy row matching scraper structure
timestamp = int(time.time())
slug = f"debug-test-article-{timestamp}"

db_row = {
    'slug': slug,
    'title': "Debug Article Title",
    'summary': "This is a debug summary.",
    'content': "This is the debug content body.",
    'title_te': "డీబగ్ ఆర్టికల్ టైటిల్",
    'summary_te': "డీబగ్ సారాంశం",
    'content_te': "ఇది డీబగ్ కంటెంట్ బాడీ.",
    'url': f"https://example.com/debug-{timestamp}",
    'author_name': "Debug Bot"
}

print(f"Attempting to insert: {db_row['slug']}")

try:
    data = supabase.table('sakhi_knowledge_hub').insert(db_row).execute()
    print("✅ Insert SUCCESS!")
    print(data.data)
except Exception as e:
    print(f"❌ Insert FAILED: {e}")
