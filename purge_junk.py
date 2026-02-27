import os
from supabase import create_client, Client
from dotenv import load_dotenv

import sys
import io

# Force UTF-8 encoding for Windows Console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass

def purge_junk():
    load_dotenv()
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    supabase: Client = create_client(url, key)

    print("--- Searching for junk articles (Baby Names, Shopping, etc.) ---")
    
    # Define patterns to sweep
    slug_patterns = ['%baby-name%', '%baby-names%', '%unique-boy%', '%unique-girl%', '%unisex-name%', '%top-baby%', '%shop%', '%store%']
    
    total_deleted = 0
    
    for pattern in slug_patterns:
        try:
            # First, check how many matches
            res = supabase.table('sakhi_knowledge_hub').select('id, slug').ilike('slug', pattern).execute()
            if res.data:
                count = len(res.data)
                print(f"🚮 Found {count} items matching '{pattern}'. Deleting...")
                
                # Delete by IDs to be safe
                ids = [item['id'] for item in res.data]
                supabase.table('sakhi_knowledge_hub').delete().in_('id', ids).execute()
                total_deleted += count
        except Exception as e:
            print(f"❌ Error purging pattern {pattern}: {e}")

    print(f"\n✅ Clean-up complete. Total articles removed: {total_deleted}")

if __name__ == "__main__":
    purge_junk()
