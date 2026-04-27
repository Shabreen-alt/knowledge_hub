import os
from supabase import create_client, Client
from dotenv import load_dotenv

def clean_database():
    load_dotenv(override=True)
    
    url = os.getenv("SUPABASE_URL")
    # Use service role key to bypass RLS if any
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_KEY")
    
    supabase: Client = create_client(url, key)

    print("Cleaning 'articles' table...")
    # Fetch all articles
    res = supabase.table("articles").select("id, source, title").execute()
    
    bad_sources = ["DEV Community", "Technology on Medium", "Sakhi Health"]
    # We keep Sakhi Medical Review, WHO, etc.
    
    to_delete = []
    for row in res.data:
        source = row.get("source")
        if source in bad_sources or not source:
            to_delete.append(row["id"])
            
    if to_delete:
        print(f"Deleting {len(to_delete)} non-healthcare articles from 'articles'...")
        for i in range(0, len(to_delete), 50):
            chunk = to_delete[i:i + 50]
            supabase.table("articles").delete().in_("id", chunk).execute()
        print("Done deleting bad sources.")
    else:
        print("No bad sources found in 'articles'.")

if __name__ == "__main__":
    clean_database()
