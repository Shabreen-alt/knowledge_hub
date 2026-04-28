import asyncio
import os
import logging
from dotenv import load_dotenv
from urllib.parse import urlparse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("../logs/scheduler.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("AutonomousScheduler")

async def run_crawl_cycle():
    """Main automated cycle that fetches both RSS and Web content."""
    logger.info("--- Starting Hybrid Automated Cycle ---")
    
    # 1. RSS Ingestion (Fast & Targeted)
    try:
        from rss_processor import process_rss_feeds
        logger.info("Step 1: Fetching RSS Feeds...")
        rss_stats = process_rss_feeds()
        logger.info(f"RSS Result: {rss_stats}")
    except Exception as e:
        logger.error(f"RSS Step failed: {e}")

    # 2. Hierarchical Crawl (Deep search for BabyCenter, NHS, etc.)
    try:
        from auto_updater import run_single_cycle
        logger.info("Step 2: Running Hierarchical Crawler (Direct Mode enabled)...")
        # Crawl domains from TRUSTED_SITES in .env
        load_dotenv(override=True)
        sites_raw = os.getenv("TRUSTED_SITES", "babycenter.com,who.int,unicef.org,nhs.uk,mayoclinic.org").split(',')
        trusted_sites = [s.strip() for s in sites_raw if s.strip()]
        
        for site in trusted_sites:
            start_url = site if site.startswith('http') else f"https://www.{site}"
            logger.info(f"Targeting Domain: {site}")
            crawl_stats = run_single_cycle(max_items=20, start_url=start_url)
            logger.info(f"Domain {site} Result: {crawl_stats}")
            
    except Exception as e:
        logger.error(f"Crawl Step failed: {e}")

    logger.info("--- Hybrid Cycle Complete ---")

async def scheduler_loop():
    logger.info("Sakhi Knowledge Hub Hybrid Scheduler starting...")
    
    while True:
        try:
            # Reload config
            load_dotenv(override=True)
            interval_min = int(os.getenv("CRAWL_INTERVAL_MINUTES", "60"))
            
            await run_crawl_cycle()
            
            logger.info(f"Cycle finished. Sleeping for {interval_min} minutes...")
            await asyncio.sleep(interval_min * 60)
        except Exception as e:
            logger.error(f"Error in scheduler loop: {e}")
            await asyncio.sleep(300) # 5 min retry

if __name__ == "__main__":
    # Mark as running for the dashboard
    with open(".automation_pid", "w") as f:
        f.write(str(os.getpid()))
        
    try:
        asyncio.run(scheduler_loop())
    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user")
    finally:
        if os.path.exists(".automation_pid"):
            os.remove(".automation_pid")
