import os
import sys
import time
import signal
import warnings
import sys
import io

# Force UTF-8 encoding for Windows Console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        pass

warnings.filterwarnings("ignore", category=FutureWarning)
from supabase import create_client, Client
from dotenv import load_dotenv
from ai_processor import ContentTransformer
from hierarchical_crawler import HierarchicalCrawler
from urllib.parse import urlparse
import certifi

# FIX: Force SSL Cert File (Commented out - causing crashes in some environments)
# os.environ['SSL_CERT_FILE'] = certifi.where()

# Restore load_dotenv
load_dotenv()

TARGET_URL = os.getenv("TARGET_URL", "https://www.babycenter.com/pregnancy")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_KEY")
# Load API Keys (Supports single or comma-separated list)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEYS") or os.getenv("GEMINI_API_KEY")
PID_FILE = ".automation_pid"

if not SUPABASE_URL or not SUPABASE_KEY:
    missing = []
    if not SUPABASE_URL: missing.append("SUPABASE_URL")
    if not SUPABASE_KEY: missing.append("SUPABASE_KEY")
    print(f"Critical Error: Missing Credentials: {', '.join(missing)}")
    print(f"   Please check your .env file at: {os.path.abspath('.env')}")
    exit(1)

# Connect to DB & AI
def init_engine():
    global supabase, ai_transformer
    try:
        print("DEBUG: Connecting to Supabase...")
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("DEBUG: Supabase connected")
        
        if GEMINI_API_KEY and GEMINI_API_KEY != "your_gemini_api_key_here":
            print("DEBUG: Initializing ContentTransformer...")
            ai_transformer = ContentTransformer(GEMINI_API_KEY)
            print("DEBUG: ContentTransformer initialized")
        else:
            ai_transformer = None
            print("DEBUG: Running without AI (Direct Mode)")
            
        return True
    except Exception as e:
        print(f"Init Error: {e}")
        return False

def log(msg):
    entry = f"[{time.strftime('%Y-%m-%d %X')}] {msg}"
    # Use console print sparingly and safely
    try:
        print(entry)
    except:
        pass
    with open("logs/automation.log", "a", encoding="utf-8") as f:
        f.write(entry + "\n")

def save_pid():
    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))

def cleanup_pid():
    if os.path.exists(PID_FILE):
        os.remove(PID_FILE)

def slugify(text):
    # Remove special characters and replace spaces with hyphens
    import re
    text = text.lower()
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    text = re.sub(r'[\s-]+', '-', text).strip('-')
    return text

def run_single_cycle(max_items=20, start_url=None):
    """Run a single crawl cycle and exit. Used by the dashboard."""
    if not init_engine():
        return {'articles': 0, 'errors': 1, 'status': 'init_failed'}
        
    log(f"[OK] Running single cycle for {start_url or TARGET_URL}...")
    crawler = HierarchicalCrawler()
    
    if not start_url:
        start_url = TARGET_URL
    
    # --- PHASE 5: SOURCE ROUTING & MULTI-SITE DISCOVERY ---
    from source_router import SourceRouter
    from gap_detector import GapDetector
    router = SourceRouter(GEMINI_API_KEY)
    gap_detector = GapDetector(GEMINI_API_KEY, supabase)
    
    # Load all trusted sites from .env
    trusted_sites_raw = os.getenv("TRUSTED_SITES", "babycenter.com").split(',')
    
    # Define primary hubs for each trusted domain
    site_hubs = {
        "who.int": "https://www.who.int/news-room/fact-sheets",
        "nhs.uk": "https://www.nhs.uk/conditions/pregnancy-and-baby/",
        "unicef.org": "https://www.unicef.org/parenting/",
        "mayoclinic.org": "https://www.mayoclinic.org/healthy-lifestyle/pregnancy-week-by-week",
        "babycenter.com": "https://www.babycenter.com/pregnancy"
    }

    discovery_queue = []
    
    # 1. Add all defined hubs to the queue
    for domain in [s.strip().lower() for s in trusted_sites_raw if s.strip()]:
        # Use specific hub if defined, otherwise try root
        hub_url = site_hubs.get(domain) or f"https://www.{domain}"
        discovery_queue.append((hub_url, ["MultiSiteDiscovery", domain]))
    
    # 2. Add current TARGET_URL if not already there
    if start_url and not any(start_url == q[0] for q in discovery_queue):
        discovery_queue.insert(0, (start_url, ["Root"]))
    
    # 3. Analyze Topic Gaps (AI) and add to queue
    log("Analyzing Topic Gaps (AI)...")
    try:
        gaps = gap_detector.detect_gaps()
    except Exception as e:
        log(f"Gap Detection skipped ({e})")
        gaps = {"missing_topics": []}
    
    if gaps and gaps.get('missing_topics'):
        for gap in gaps['missing_topics'][:3]:
            try:
                source_name, source_url = router.route_topic(gap['topic'])
                log(f"Routing gap '{gap['topic']}' to {source_name}: {source_url}")
                discovery_queue.append((source_url, ["GapDiscovery", gap['topic']]))
            except:
                continue

    log(f"Starting crawl for {len(discovery_queue)} sources... (Please wait, this will continue even if AI is limited)")

    stats = {'articles': 0, 'errors': 0}
    items_processed = 0

    for initial_item in discovery_queue:
        start_url, initial_path = initial_item
        for item in crawler.discover_hierarchy(start_url):
            if items_processed >= max_items:
                log("Reached item limit for single run.")
                break

            url, kind, path = item

            # Optimization: Skip non-health content (Names, Shopping, etc.)
            if any(x in url.lower() for x in ['baby-names', 'baby-name', 'names', 'shop', 'store']):
                continue

            if kind == "potential_article":
                try:
                    # --- PHASE 3: INCREMENTAL CRAWLING (HASH CHECK) ---
                    # First, extract content to get title and hash
                    data = crawler.extract_content(url)
                    if not data:
                        log(f"Skipped: Could not extract content from {url}")
                        items_processed += 1
                        continue

                    current_hash = data.get('hash')
                    
                    try:
                        # Check if we've seen this URL and if content has changed
                        existing_state = supabase.table('crawl_state').select('content_hash').eq('url', url).execute()
                            
                        # --- RESILIENCE CHECK ---
                        mem_res = supabase.table('crawl_state').select('content_hash, failure_count').eq('url', url).execute()
                        mem = mem_res.data[0] if mem_res.data else {}
                    except:
                        mem = {}
                    failure_count = mem.get('failure_count', 0)
                    
                    if failure_count >= 3:
                        log(f"Skipping {url}: Max failures reached (3/3).")
                        items_processed += 1
                        continue

                    if mem.get('content_hash') == current_hash:
                        log(f"Skipping: Content unchanged for {url}")
                        supabase.table('crawl_state').update({
                            'processing_status': 'skipped_unchanged',
                            'last_processed_at': time.strftime('%Y-%m-%dT%H:%M:%S%z')
                        }).eq('url', url).execute()
                        items_processed += 1
                        continue
                        
                    log(f"[TRANSFORM] Processing: Article: {data['title'][:40]}...")
                    
                    transformed = None
                    if GEMINI_API_KEY and GEMINI_API_KEY != "your_gemini_api_key_here":
                        try:
                            transformed = ai_transformer.transform_content(data['title'], data['content'])
                        except Exception as e:
                            log(f"AI Transformation failed, falling back to Direct Mode: {e}")

                    if transformed:
                        # --- AI Mode Path (High-Fidelity) ---
                        from url_utils import clean_url
                        # Clean slug: Always use the title for a clean, predictable slug
                        safe_slug = slugify(transformed.get('title_en', data['title']))
                        
                        db_row = {
                            'slug': safe_slug,
                            'title': transformed.get('title_en', data['title']),
                            'summary': transformed.get('summary_en', ''),
                            'content': transformed.get('content_en', data['content']),
                            'title_te': transformed.get('title_te', ''),
                            'summary_te': transformed.get('summary_te', ''),
                            'content_te': transformed.get('content_te', ''),
                            'author_name': transformed.get('author_name', "Sakhi Medical Board"),
                            'updated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                            'life_stage_id': transformed.get('life_stage_id', 1),
                            'perspective_id': transformed.get('perspective_id', 1),
                            'read_time_minutes': transformed.get('read_time_minutes', max(1, len(data['content'].split()) // 200)),
                            'is_featured': False
                        }
                        
                        try:
                            # Intelligent Merge: Upsert on 'slug' conflict to prevent duplicates
                            # Note: We now exclusively use sakhi_knowledge_hub as requested
                            supabase.table('sakhi_knowledge_hub').upsert(db_row, on_conflict='slug').execute()
                            
                            stats['articles'] += 1
                            log(f"[SUCCESS] AI Processed & Saved: {db_row['title'][:30]}")
                            
                            try:
                                # Mark as processed in state
                                supabase.table('crawl_state').upsert({
                                    'url': url,
                                    'content_hash': current_hash,
                                    'last_processed_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
                                    'processing_status': 'processed'
                                }, on_conflict='url').execute()
                            except:
                                pass
                            
                            items_processed += 1
                            continue 
                        except Exception as e:
                            log(f"[ERROR] AI Save Error: {e}")
                    
                    # --- GAP FIX: Direct Mode Fallback ---
                    from url_utils import is_smart_match, clean_url, is_high_quality
                    
                    # If AI is skipped or failed, use raw data if it matches our smart criteria
                    if not transformed:
                        if not is_smart_match(data['title'], data['content']):
                            log(f"Skipped: Article does not match smart criteria (Direct Mode)")
                            continue
                            
                        if not is_high_quality(data['title'], data['content']):
                            log(f"Skipped: Low quality/Broken content detected (Direct Mode)")
                            continue
                            
                        # --- GAP FIX: Live Link Verification ---
                        try:
                            import requests
                            resp = requests.head(url, timeout=10, allow_redirects=True, headers={'User-Agent': 'Mozilla/5.0'})
                            if resp.status_code >= 400:
                                log(f"Skipped: Dead link detected ({resp.status_code})")
                                continue
                        except:
                            log(f"Skipped: Unreachable link")
                            continue
                        
                        log(f"[DIRECT MODE] Saving raw article: {data['title'][:30]}")
                        
                        # Always use title for Direct Mode slugs too
                        safe_slug = slugify(data['title'])
                        
                        db_row = {
                            'slug': safe_slug,
                            'title': data['title'],
                            'summary': data['content'][:300] + "...",
                            'content': data['content'],
                            'title_te': "", # No translation in Direct Mode
                            'summary_te': "",
                            'content_te': "",
                            'author_name': "Source Website",
                            'updated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                            'life_stage_id': 1, # Default
                            'perspective_id': 1, # Default
                            'read_time_minutes': max(1, len(data['content'].split()) // 200),
                            'is_featured': False
                        }
                        
                        try:
                            supabase.table('sakhi_knowledge_hub').upsert(db_row, on_conflict='slug').execute()
                            
                            stats['articles'] += 1
                            log(f"[SUCCESS] Saved via Direct Mode: {db_row['title'][:30]}")
                        except Exception as e:
                            log(f"[ERROR] Direct Mode DB Error: {e}")
                    
                    items_processed += 1
                    items_processed += 1
                    time.sleep(0.5)
                except Exception as e:
                    log(f"Error on {url}: {e}")
                    try:
                        new_fail = mem.get('failure_count', 0) + 1
                        supabase.table('crawl_state').upsert({'url': url, 'failure_count': new_fail, 'processing_status': 'failed', 'http_status_code': 500}, on_conflict='url').execute()
                    except:
                        pass
                    stats['errors'] += 1
                    items_processed += 1 # Increment to count towards max_items

    log(f"Single Cycle Done. Added {stats['articles']} articles, {stats['errors']} errors.")
    return stats

def run_continuous_loop():
    save_pid()
    log("Deep Hierarchical Agent Started (Continuous Mode)")

    try:
        while True:
            stats = run_single_cycle(max_items=200)
            log(f"Sleeping 30 mins before next cycle...")
            time.sleep(1800)

    except KeyboardInterrupt:
        log("Agent Stopped")
    finally:
        cleanup_pid()

if __name__ == "__main__":
    if "--once" in sys.argv:
        run_single_cycle(max_items=200)
    else:
        run_continuous_loop()
