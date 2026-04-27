import os
import requests
from supabase import create_client, Client
from dotenv import load_dotenv

def cleanup_broken_links():
    load_dotenv(override=True)
    
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    
    if not url or not key:
        print("Missing credentials.")
        return

    supabase: Client = create_client(url, key)
    
    print("Fetching all articles from 'sakhi_knowledge_hub' for health check...")
    res = supabase.table('sakhi_knowledge_hub').select('id, url, title').execute()
    
    if not res.data:
        print("No articles to check.")
        return
        
    print(f"Verifying {len(res.data)} links...")
    
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
    
    broken_count = 0
    for article in res.data:
        link = article['url']
        title = article['title']
        
        try:
            resp = requests.head(link, headers=headers, timeout=10, allow_redirects=True)
            if resp.status_code != 200:
                print(f"  [BROKEN] {resp.status_code} - {title[:30]}")
                supabase.table('sakhi_knowledge_hub').delete().eq('id', article['id']).execute()
                broken_count += 1
            else:
                # Still 200, good
                pass
        except Exception as e:
            print(f"  [ERROR] {title[:30]}: {e}")
            supabase.table('sakhi_knowledge_hub').delete().eq('id', article['id']).execute()
            broken_count += 1
            
    print(f"Cleanup Complete. Removed {broken_count} broken articles.")

if __name__ == "__main__":
    cleanup_broken_links()
