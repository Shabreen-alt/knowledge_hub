import os
from supabase import create_client, Client
from dotenv import load_dotenv
import certifi
import json
import time

os.environ['SSL_CERT_FILE'] = certifi.where()
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

try:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
except Exception as e:
    print(f"❌ Init Error: {e}")
    exit(1)

# Minimal Payload (Old Schema only: slug, title, content)
slug = f"debug-minimal-{int(time.time())}"
db_row = {
    'slug': slug,
    'title': 'Debug Minimal Title',
    'content': 'Debug Minimal Content',
    # 'url': ... excluded
    # 'title_te': ... excluded
}

print("Attempting MINIMAL Insert (Old Schema):")
print(json.dumps(db_row, indent=2))

try:
    # Attempt insert
    data = supabase.table('sakhi_knowledge_hub').insert(db_row).execute()
    print("✅ MINIMAL Insert SUCCESS!")
    print(data)
    
    # Clean up
    print("Cleaning up test row...")
    supabase.table('sakhi_knowledge_hub').delete().eq('slug', slug).execute()
    
except Exception as e:
    print(f"❌ MINIMAL Insert FAILED: {e}")
