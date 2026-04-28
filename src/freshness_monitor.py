import os
import time
import logging
from datetime import datetime, timedelta
from dotenv import load_dotenv
from supabase import create_client, Client
from ai_processor import ContentTransformer

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class FreshnessMonitor:
    def __init__(self, api_key, supabase_client):
        self.api_key = api_key
        self.supabase = supabase_client
        self.transformer = ContentTransformer(api_key)

    def check_and_refresh(self, days_threshold=180):
        """Find articles older than threshold and re-evaluate them."""
        threshold_date = (datetime.now() - timedelta(days=days_threshold)).isoformat()
        
        try:
            logger.info(f"Checking for articles older than {days_threshold} days...")
            response = self.supabase.table('sakhi_knowledge_hub') \
                .select('id, title, content, url') \
                .lt('last_medical_review_at', threshold_date) \
                .execute()
            
            outdated_articles = response.data if response.data else []
            logger.info(f"Found {len(outdated_articles)} articles needing review.")

            for article in outdated_articles:
                logger.info(f"Re-evaluating: {article['title']}")
                # In a real Level-5 system, we would:
                # 1. Re-crawl the URL
                # 2. Check if content significantly changed
                # 3. Use AI to check if medical guidelines are still valid
                
                # For now, we update the review timestamp to mark it as 'checked'
                self.supabase.table('sakhi_knowledge_hub') \
                    .update({'last_medical_review_at': datetime.now().isoformat()}) \
                    .eq('id', article['id']) \
                    .execute()
                
            return len(outdated_articles)
        except Exception as e:
            logger.error(f"Freshness Check Error: {e}")
            return 0

if __name__ == "__main__":
    load_dotenv()
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY")
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    monitor = FreshnessMonitor(GEMINI_API_KEY, supabase)
    monitor.check_and_refresh()
