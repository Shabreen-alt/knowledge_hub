import os
from supabase import create_client, Client
from dotenv import load_dotenv
import certifi
import json

os.environ['SSL_CERT_FILE'] = certifi.where()
load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

try:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
except Exception as e:
    print(f"❌ Init Error: {e}")
    exit(1)

db_row = {
    'slug': 'debug-test-article-v3', # Changed slug to v3
    'title': 'Debug Article Title',
    'summary': 'Debug Summary',
    'content': 'Debug Content',
    'title_te': 'డీబగ్ శీర్షిక',
    'summary_te': 'డీబగ్ సారాంశం',
    'content_te': 'డీబగ్ కంటెంట్',
    'url': 'https://debug.com/test-article-v3'
}

print("Attempting UPSERT:")
try:
    data = supabase.table('sakhi_knowledge_hub').upsert(db_row, on_conflict='slug').execute()
    print("✅ Insert SUCCESS!")
    print(data)
except Exception as e:
    print(f"❌ Insert Exception: {e}")
    if "PGRST204" in str(e):
        print("⚠️ Detected PGRST204 (No Content) - checking if row exists anyway...")

print("--- Verifying Insert ---")
try:
    verify = supabase.table('sakhi_knowledge_hub').select("*").eq('slug', 'debug-test-article-v3').execute()
    if verify.data:
        print("✅ VERIFIED: Row exists in DB!")
        print(verify.data)
    else:
        print("❌ VERIFICATION FAILED: Row not found.")
except Exception as e:
    print(f"❌ Verification Error: {e}")
