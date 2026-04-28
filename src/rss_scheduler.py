import asyncio
import os
import logging
from dotenv import load_dotenv
from rss_processor import process_rss_feeds

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("../logs/rss_scheduler.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("RSSScheduler")

async def scheduler_loop():
    logger.info("RSS Scheduler starting...")
    
    while True:
        try:
            # Reload env to allow dynamic interval changes
            load_dotenv(override=True)
            
            interval_min = int(os.getenv("CRAWL_INTERVAL_MINUTES", "60"))
            logger.info(f"Triggering RSS ingestion job. Next run in {interval_min} minutes.")
            
            stats = process_rss_feeds()
            
            logger.info(f"Job completed: {stats}")
            
            # Sleep for the configured interval
            await asyncio.sleep(interval_min * 60)
            
        except Exception as e:
            logger.error(f"Error in scheduler loop: {e}")
            # Wait a bit before retrying after an error
            await asyncio.sleep(60)

if __name__ == "__main__":
    try:
        asyncio.run(scheduler_loop())
    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user")
