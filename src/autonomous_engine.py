import asyncio
import logging
import os
import json
from dotenv import load_dotenv
from supabase import create_client
from urllib.parse import urlparse

# Import level-6 components
from async_crawler import AsyncCrawler
from source_trust_engine import SourceTrustEngine
from ai_processor import ContentTransformer
from ai_reviewer import ContentReviewer

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("AutonomousEngine")

class AutonomousEngine:
    def __init__(self, base_domain=None):
        load_dotenv()
        self.url = os.getenv("SUPABASE_URL")
        self.key = os.getenv("SUPABASE_KEY")
        self.gemini_key = os.getenv("GEMINI_API_KEY")
        self.target_url = base_domain or os.getenv("TARGET_URL")
        
        self.supabase = create_client(self.url, self.key)
        
        # Initialize sub-engines
        self.trust_engine = SourceTrustEngine()
        self.transformer = ContentTransformer(self.gemini_key)
        self.reviewer = ContentReviewer(self.gemini_key)
        
        self.article_queue = asyncio.Queue()
        self.stats = {"processed": 0, "saved": 0, "duplicates": 0, "low_quality": 0}

    async def process_article(self):
        """Worker that processes articles from the queue."""
        while True:
            data = await self.article_queue.get()
            url = data["url"]
            html = data["html"]
            
            try:
                logger.info("Processing: " + url)
                
                # 1. Trust Evaluation
                trust = self.trust_engine.evaluate_source(url)
                
                from hierarchical_crawler import HierarchicalCrawler
                crawler = HierarchicalCrawler(self.target_url)
                article_data = crawler.extract_from_html(html, url)
                
                if not article_data:
                    self.article_queue.task_done()
                    continue
                
                raw_text = article_data['content']
                title = article_data['title']

                # Note: Semantic Deduplication disabled for Core Four architecture
                # (Memory is handled by crawl_state and upsert)

                # 4. AI Transformation
                transformed = self.transformer.transform_content(title, raw_text)
                if not transformed:
                    self.article_queue.task_done()
                    continue

                # 5. AI Review (Quality, Risk, Bias)
                review = self.reviewer.review_content(transformed)
                
                # 6. Publishing Tier Logic (Phase 6)
                publish_status = "REVIEW_REQUIRED"
                auto_publish = False
                
                q_score = review.get('quality_score', 0)
                risk = review.get('medical_risk', 'HIGH')
                bias = review.get('bias_score', 100)
                trust_score = trust.get('trust_score', 0)
                
                if q_score >= 90 and risk == 'LOW' and trust_score >= 75 and bias < 30:
                    publish_status = "AUTO"
                    auto_publish = True
                elif q_score >= 75 and risk != 'HIGH':
                    publish_status = "FLAGGED"
                
                # 7. Prepare DB Row
                import time
                slug = urlparse(url).path.strip('/') or 'home'
                
                # Basic read time calculation (200 words per minute)
                word_count = len(transformed.get('content_en', '').split())
                read_time = max(1, word_count // 200)

                db_row = {
                    "slug": slug,
                    "url": url, # Retained for crawl_state link
                    "title": transformed.get('title_en'),
                    "summary": transformed.get('summary_en'),
                    "content": transformed.get('content_en'),
                    "title_te": transformed.get('title_te'),
                    "summary_te": transformed.get('summary_te'),
                    "content_te": transformed.get('content_te'),
                    "author_name": "Sakhi Medical Review Board",
                    "read_time_minutes": read_time,
                    "is_featured": q_score >= 95,
                    "updated_at": time.strftime('%Y-%m-%d %H:%M:%S'),
                    "life_stage_id": transformed.get('life_stage_id', 1),
                    "perspective_id": transformed.get('perspective_id', 1)
                }

                # 8. Upsert (Streamlined - No Versioning)
                res = self.supabase.table('sakhi_knowledge_hub').upsert(db_row, on_conflict='slug').execute()
                
                if res.data:
                    self.stats["saved"] += 1
                    logger.info(f"Article Saved: {slug} (Quality: {q_score})")
                
                # Note: Citations, Graph, and Versioning disabled for Core Four architecture

            except Exception as e:
                logger.error(f"Critical failure processing {url}: {e}", exc_info=True)
            
            self.article_queue.task_done()

    async def get_governance(self):
        """Reads dynamic configuration from the supervisor."""
        try:
            if os.path.exists("governance.json"):
                with open("governance.json", "r") as f:
                    return json.load(f)
        except:
            pass
        return {"max_concurrent": 5, "ai_model": "gemini-2.0-flash"}

    async def run(self):
        logger.info(f"Level-6 Engine Launching for: {self.target_url}")
        gov = await self.get_governance()
        max_workers = int(os.getenv("MAX_CONCURRENCY", gov.get("max_concurrent", 5)))
        
        sites_raw = os.getenv("TRUSTED_SITES", "babycenter.com").split(',')
        allowed_domains = [d.strip().lower().replace('www.', '') for d in sites_raw]
        crawl_subdomains = os.getenv("CRAWL_SUBDOMAINS", "true").lower() == "true"

        # Start Crawler in background
        crawler = AsyncCrawler(
            self.target_url, 
            max_concurrent=max_workers,
            allowed_domains=allowed_domains,
            crawl_subdomains=crawl_subdomains
        )
        crawler_task = asyncio.create_task(crawler.start(self.article_queue, limit=100))
        
        # Start Worker Pool (Async)
        workers = [asyncio.create_task(self.process_article()) for _ in range(max_workers)]
        
        # Wait for crawler to finish discovery
        await crawler_task
        
        # Wait for queue to be fully processed
        await self.article_queue.join()
        
        # Cleanup workers
        for w in workers:
            w.cancel()
            
        logger.info(f"System Idle. Stats: {self.stats}")

if __name__ == "__main__":
    engine = AutonomousEngine()
    asyncio.run(engine.run())
