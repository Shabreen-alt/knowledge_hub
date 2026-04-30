import os
import feedparser
import logging
from datetime import datetime
from supabase import create_client, Client
from dotenv import load_dotenv
import re
from urllib.parse import urlparse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/rss_automation.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("RSSProcessor")

def clean_html(raw_html):
    """Remove HTML tags from a string."""
    if not raw_html:
        return ""
    cleanr = re.compile('<.*?>')
    cleantext = re.sub(cleanr, '', raw_html)
    return cleantext.strip()

def process_rss_feeds():
    load_dotenv(override=True)
    
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    
    if not url or not key or key == "your_service_role_key_here":
        logger.error("Missing SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY in .env")
        return {"inserted": 0, "skipped": 0, "errors": 1}

    supabase: Client = create_client(url, key)
    
    feeds_str = os.getenv("RSS_FEEDS", "")
    feeds = [f.strip() for f in feeds_str.split(",") if f.strip()]
    
    stats = {"inserted": 0, "skipped": 0, "errors": 0}
    
    for feed_url in feeds:
        try:
            logger.info(f"Fetching feed: {feed_url}")
            feed = feedparser.parse(feed_url)
            
            if feed.bozo:
                logger.warning(f"Possible issue with feed {feed_url}: {feed.bozo_exception}")
            
            source_name = feed.feed.get("title", feed_url)
            
            for entry in feed.entries:
                try:
                    title = entry.get("title", "Untitled").strip()
                    link = entry.get("link", "").strip()
                    
                    if not link:
                        continue
                        
                    # Extract description/summary
                    description = entry.get("description", entry.get("summary", ""))
                    description = clean_html(description)
                    if len(description) > 500:
                        description = description[:497] + "..."
                    
                    # Date parsing
                    published_at = None
                    if "published_parsed" in entry:
                        published_at = datetime(*entry.published_parsed[:6]).isoformat()
                    elif "updated_parsed" in entry:
                        published_at = datetime(*entry.updated_parsed[:6]).isoformat()
                    else:
                        published_at = datetime.utcnow().isoformat()
                        
                    # --- GAP FIX: Smart Filtering & URL Cleaning ---
                    from url_utils import clean_url, is_smart_match, is_high_quality
                    link = clean_url(link)
                    
                    if not is_smart_match(title, description):
                        continue
                        
                    if not is_high_quality(title, description):
                        logger.warning(f"Skipping low quality/broken content: {title}")
                        continue
                    
                    # --- GAP FIX: Live Link Verification ---
                    try:
                        import requests
                        resp = requests.head(link, timeout=10, allow_redirects=True, headers={'User-Agent': 'Mozilla/5.0'})
                        if resp.status_code >= 400:
                            logger.warning(f"Skipping dead link ({resp.status_code}): {link}")
                            continue
                    except:
                        logger.warning(f"Skipping unreachable link: {link}")
                        continue

                    # --- AI TRANSFORMATION & FULL CONTENT ---
                    from ai_processor import ContentTransformer
                    from hierarchical_crawler import HierarchicalCrawler
                    from auto_updater import slugify
                    
                    # 1. Fetch Full Content
                    crawler = HierarchicalCrawler()
                    full_content_data = crawler.extract_content(link)
                    
                    raw_content = full_content_data['content'] if full_content_data else description
                    
                    # 2. Transform with AI
                    gemini_key = os.getenv("GEMINI_API_KEY")
                    transformer = ContentTransformer(gemini_key)
                    transformed = transformer.transform_content(title, raw_content)
                    
                    if not transformed:
                        logger.warning(f"Transformation failed for {title}. Skipping.")
                        continue
                        
                    # 3. Store in sakhi_knowledge_hub (Detailed Table)
                    # Clean slug: Always use the title for a clean, predictable slug
                    safe_slug = slugify(transformed.get('title_en', title))
                    
                    db_row = {
                        'slug': safe_slug,
                        'title': transformed.get('title_en', title),
                        'summary': transformed.get('summary_en', description),
                        'content': transformed.get('content_en', raw_content),
                        'title_te': transformed.get('title_te', ''),
                        'summary_te': transformed.get('summary_te', ''),
                        'content_te': transformed.get('content_te', ''),
                        'author_name': "Sakhi Medical Board",
                        'updated_at': datetime.utcnow().isoformat()
                    }
                    
                    try:
                        supabase.table('sakhi_knowledge_hub').upsert(db_row, on_conflict='slug').execute()
                    except Exception as e:
                        logger.error(f"Error saving to sakhi_knowledge_hub: {e}")

                    # Note: articles table removed as requested. We only use sakhi_knowledge_hub.
                    stats["inserted"] += 1
                    
                except Exception as e:
                    # Check if it's a duplicate key error
                    error_msg = str(e)
                    if "duplicate key" in error_msg.lower() or "unique constraint" in error_msg.lower():
                        stats["skipped"] += 1
                        logger.debug(f"Skipped duplicate: {link}")
                    else:
                        stats["errors"] += 1
                        logger.error(f"Error processing entry {link}: {e}")
                        
        except Exception as e:
            stats["errors"] += 1
            logger.error(f"Error fetching feed {feed_url}: {e}")
            
    logger.info(f"Job Summary - Inserted: {stats['inserted']}, Skipped: {stats['skipped']}, Errors: {stats['errors']}")
    return stats

if __name__ == "__main__":
    process_rss_feeds()
