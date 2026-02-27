import os
from supabase import create_client, Client
from dotenv import load_dotenv
import certifi

# os.environ['SSL_CERT_FILE'] = certifi.where()
load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

try:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
except Exception as e:
    print(f"❌ Init Error: {e}")
    exit(1)

print("Checking for 'url' column...")
try:
    # Try selecting just the 'url' column
    data = supabase.table('sakhi_knowledge_hub').select('url').limit(1).execute()
    print("✅ Column 'url' EXISTS!")
    print(data)
except Exception as e:
    print(f"❌ Column Check Failed: {e}")
    if "Could not find the 'url' column" in str(e):
        print("CONFIRMED: The 'url' column is MISSING from the database schema.")
