import os
from supabase import create_client
from dotenv import load_dotenv

def reset_memory():
    project_dir = r"c:\Users\shabreen\OneDrive\Desktop\knowledge\knowledge_hub_articles"
    dotenv_path = os.path.join(project_dir, '.env')
    load_dotenv(dotenv_path)
    
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_KEY")
    supabase = create_client(url, key)
    
    print("Clearing Crawler Memory for a Fresh Fetch...")
    try:
        # Delete all records from crawl_state
        res = supabase.table("crawl_state").delete().neq("url", "placeholder").execute()
        print("Memory Reset SUCCESS! The system now thinks it has never visited any website.")
    except Exception as e:
        print(f"Error resetting memory: {e}")

if __name__ == "__main__":
    reset_memory()
