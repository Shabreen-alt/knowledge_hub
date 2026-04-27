import os
from supabase import create_client, Client
from dotenv import load_dotenv

def fix_links():
    load_dotenv(override=True)
    
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    
    if not url or not key:
        print("Missing credentials.")
        return

    supabase: Client = create_client(url, key)
    
    print("Fetching articles to check for broken links...")
    res = supabase.table('articles').select('id, link, title').execute()
    
    if not res.data:
        print("No articles found.")
        return
        
    updated_count = 0
    for article in res.data:
        link = article.get('link', '')
        if link and not link.startswith('http'):
            new_link = f"https://{link}"
            print(f"Fixing link for: {article['title'][:30]}...")
            print(f"  Old: {link}")
            print(f"  New: {new_link}")
            
            try:
                supabase.table('articles').update({'link': new_link}).eq('id', article['id']).execute()
                updated_count += 1
            except Exception as e:
                print(f"Error updating {article['id']}: {e}")
                
    print(f"Finished! Updated {updated_count} links.")

if __name__ == "__main__":
    fix_links()
