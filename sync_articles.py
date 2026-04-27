import os
from dotenv import load_dotenv
from supabase import create_client
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SyncArticles")

load_dotenv()
url = os.getenv("SUPABASE_URL")
key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_KEY")

def sync():
    try:
        supabase_url = url
        if supabase_url.endswith('/rest/v1/'):
            supabase_url = supabase_url.replace('/rest/v1/', '')
        
        supabase = create_client(supabase_url, key)
        logger.info(f"Connected to Supabase at {supabase_url}.")

        # Fetch from sakhi_knowledge_hub
        logger.info("Fetching articles from sakhi_knowledge_hub...")
        res = supabase.table('sakhi_knowledge_hub').select('*').execute()
        
        if not res.data:
            logger.warning("No articles found in sakhi_knowledge_hub.")
            return

        # Sync to 'articles' table removed as requested.
        logger.info("Sync complete. (Note: External 'articles' table sync is disabled)")

    except Exception as e:
        logger.error(f"Critical sync failure: {e}")

if __name__ == "__main__":
    sync()
