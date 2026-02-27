import asyncio
import time
import os
import sys
import logging
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("scheduler.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("AutonomousScheduler")

class Scheduler:
    def __init__(self):
        self.tasks = []
        self.is_running = True

    async def run_task(self, name, freq_seconds_default, func, *args):
        """Generic wrapper to run a task repeatedly. Reloads timing from .env."""
        while self.is_running:
            try:
                # Dynamic config reload
                from dotenv import load_dotenv
                load_dotenv(override=True)
                
                # Update interval if it's the CrawlEngine
                interval = freq_seconds_default
                if name == "CrawlEngine":
                    iv_min = int(os.getenv("CRAWL_INTERVAL_MINUTES", "60"))
                    interval = iv_min * 60

                logger.info(f"STARTING task: {name}")
                start_time = time.time()
                
                # Check if func is a coroutine or regular function
                if asyncio.iscoroutinefunction(func):
                    await func(*args)
                else:
                    func(*args)
                
                duration = time.time() - start_time
                logger.info(f"COMPLETED task: {name} (Duration: {duration:.2f}s)")
                logger.info(f"Task {name} sleeping for {interval}s...")
                await asyncio.sleep(interval)
            except Exception as e:
                logger.error(f"ERROR in task {name}: {e}", exc_info=True)
                await asyncio.sleep(60) # Fail-safe sleep

    async def run_gap_detection(self):
        """Phase 4 logic: Trigger gap detection weekly."""
        from gap_detector import GapDetector
        from supabase import create_client
        from dotenv import load_dotenv
        load_dotenv(override=True)
        
        supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))
        detector = GapDetector(os.getenv("GEMINI_API_KEY"), supabase)
        
        logger.info("Analyzing Topic Gaps (AI)...")
        detector.detect_gaps()

    async def run_crawl_cycle(self):
        """The main async engine. Loops through domains from .env."""
        from autonomous_engine import AutonomousEngine
        from auto_updater import run_single_cycle
        from dotenv import load_dotenv
        load_dotenv(override=True)
        
        sites_raw = os.getenv("TRUSTED_SITES", "").split(',')
        trusted_sites = [s.strip() for s in sites_raw if s.strip()]
        
        if not trusted_sites:
            logger.warning("No TRUSTED_SITES found in .env. Skipping cycle.")
            return

        logger.info(f"Starting Autonomous Engine Cycle for {len(trusted_sites)} domains...")
        
        grand_stats = {'scanned': 0, 'articles': 0, 'errors': 0}
        
        for site in trusted_sites:
            start_url = site if site.startswith('http') else f"https://www.{site}"
            logger.info(f"Targeting Domain: {site}")
            
            # Execute cycle
            cycle_stats = run_single_cycle(max_items=50, start_url=start_url)
            
            grand_stats['articles'] += cycle_stats.get('articles', 0)
            grand_stats['errors'] += cycle_stats.get('errors', 0)
        
        logger.info("==========================================")
        logger.info("CYCLE SUMMARY REPORT")
        logger.info(f"New Articles Added: {grand_stats['articles']}")
        logger.info(f"Failures/Errors:    {grand_stats['errors']}")
        logger.info("==========================================")

    async def monitor_system_health(self):
        """Phase 9 logic: Track system vitals."""
        # Check supervisor health or log basic stats
        logger.info("System Health Check: ACTIVE")
        pass

    async def start(self):
        logger.info("Level-6 Autonomous Scheduler Started (Dynamic Config Mode)")
        
        await asyncio.gather(
            self.run_task("CrawlEngine", 3600, self.run_crawl_cycle),
            self.run_task("GapDetector", 604800, self.run_gap_detection),
            self.run_task("HealthMonitor", 600, self.monitor_system_health)
        )

if __name__ == "__main__":
    scheduler = Scheduler()
    try:
        asyncio.run(scheduler.start())
    except KeyboardInterrupt:
        logger.info("Scheduler stopped by user")
