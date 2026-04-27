import os
import requests
from supabase import create_client
from dotenv import load_dotenv

def purge_dead_links():
    load_dotenv(override=True)
    
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    
    if not url or not key:
        print("Missing credentials.")
        return

    supabase = create_client(url, key)
    
    print("Fetching all articles for live link verification...")
    res = supabase.table('articles').select('id, link, title').execute()
    
    if not res.data:
        print("No articles found.")
        return
        
    total = len(res.data)
    purged = 0
    
    # We use a real browser-like User-Agent to avoid being blocked by some sites
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}

    for article in res.data:
        link = article['link']
        title = article['title']
        
        try:
            # Check if the page exists
            resp = requests.get(link, headers=headers, timeout=15, allow_redirects=True)
            
            # If status is 404 or page says "Not Found"
            is_404 = (resp.status_code == 404)
            is_placeholder = "404" in resp.text[:1000] or "Page Not Found" in resp.text[:1000]
            
            if is_404 or is_placeholder:
                print(f"DELETING: {title[:40]}... (Status: {resp.status_code})")
                supabase.table('articles').delete().eq('id', article['id']).execute()
                purged += 1
            else:
                # print(f"OK: {title[:40]}")
                pass
                
        except Exception as e:
            print(f"ERROR checking {title[:40]}: {e}")
            # If connection is totally dead, maybe delete it too?
            # supabase.table('articles').delete().eq('id', article['id']).execute()
            # purged += 1
            
    print(f"Verification complete. Total Articles: {total}. Purged: {purged}.")

if __name__ == "__main__":
    purge_dead_links()
