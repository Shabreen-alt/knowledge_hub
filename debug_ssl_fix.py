import os
import time
import certifi
from supabase import create_client, Client
from dotenv import load_dotenv

# FIX: Force SSL Cert File
# os.environ['SSL_CERT_FILE'] = certifi.where()
# print(f"Set SSL_CERT_FILE to: {os.environ['SSL_CERT_FILE']}")

load_dotenv()

url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_KEY")

if not url or not key:
    print("[CRITICAL] Missing Credentials")
    exit(1)

print("Initializing Supabase Client...")
try:
    supabase: Client = create_client(url, key)
    print("Client Initialized.")
except Exception as e:
    print(f"[INIT FAILED] {e}")
    exit(1)

# Dummy row matching scraper structure
timestamp = int(time.time())
slug = f"debug-test-article-{timestamp}"

db_row = {
    'slug': slug,
    'title': "Debug Article SSL Fix",
    'summary': "Testing SSL fix execution.",
    'content': "Content for SSL test.",
    'title_te': "Test",
    'summary_te': "Test",
    'content_te': "Test",
    'url': f"https://example.com/debug-{timestamp}",
}

print(f"Attempting to insert: {db_row['slug']}")

try:
    data = supabase.table('sakhi_knowledge_hub').insert(db_row).execute()
    print("[SUCCESS] Insert SUCCESS!")
    print(data.data)
except Exception as e:
    print(f"[FAILED] Insert FAILED: {e}")
