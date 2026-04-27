import os
from supabase import create_client, Client
from dotenv import load_dotenv
from url_utils import is_high_quality

def cleanup():
    load_dotenv(override=True)
    
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    
    if not url or not key:
        print("Missing credentials.")
        return

    supabase: Client = create_client(url, key)
    
    print("Fetching all articles for quality check...")
    res = supabase.table('articles').select('*').execute()
    
    if not res.data:
        print("No articles found.")
        return
        
    total = len(res.data)
    broken_ids = []
    
    for article in res.data:
        title = article.get('title', '')
        desc = article.get('description', '')
        
        if not is_high_quality(title, desc):
            broken_ids.append(article['id'])
            print(f"Marked for deletion: {title[:50]}...")
            
    if not broken_ids:
        print("Success! No broken articles detected.")
        return
        
    print(f"Found {len(broken_ids)} broken/low-quality articles out of {total}.")
    confirm = input(f"Are you sure you want to DELETE these {len(broken_ids)} articles? (y/n): ")
    
    if confirm.lower() == 'y':
        for b_id in broken_ids:
            try:
                supabase.table('articles').delete().eq('id', b_id).execute()
            except Exception as e:
                print(f"Error deleting {b_id}: {e}")
        print("Cleanup complete.")
    else:
        print("Cleanup cancelled.")

if __name__ == "__main__":
    cleanup()
