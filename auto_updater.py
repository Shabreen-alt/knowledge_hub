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
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
PID_FILE = ".automation_pid"

if not SUPABASE_URL or not SUPABASE_KEY or not GEMINI_API_KEY:
    missing = []
    if not SUPABASE_URL: missing.append("SUPABASE_URL")
    if not SUPABASE_KEY: missing.append("SUPABASE_KEY")
    if not GEMINI_API_KEY: missing.append("GEMINI_API_KEY")
    print(f"Critical Error: Missing Credentials: {', '.join(missing)}")
    print(f"   Please check your .env file at: {os.path.abspath('.env')}")
    exit(1)

# Connect to DB & AI
try:
    print("DEBUG: Connecting to Supabase...")
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
    print("DEBUG: Supabase connected")
    print("DEBUG: Initializing ContentTransformer...")
    ai_transformer = ContentTransformer(GEMINI_API_KEY)
    print("DEBUG: ContentTransformer initialized")
except Exception as e:
    print(f"Init Error: {e}")
    exit(1)

def log(msg):
    entry = f"[{time.strftime('%Y-%m-%d %X')}] {msg}"
    # Use console print sparingly and safely
    try:
        print(entry)
    except:
        pass
    with open("automation.log", "a", encoding="utf-8") as f:
        f.write(entry + "\n")

def save_pid():
    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))

def cleanup_pid():
    if os.path.exists(PID_FILE):
        os.remove(PID_FILE)

def slugify(text):
    return text.lower().replace(' ', '-').replace("'", "").replace("?", "").replace("/", "-")

def run_single_cycle(max_items=20):
    """Run a single crawl cycle and exit. Used by the dashboard."""
    log("[OK] Running single cycle...")
    crawler = HierarchicalCrawler()
    
    # --- PHASE 5: SOURCE ROUTING ---
    from source_router import SourceRouter
    from gap_detector import GapDetector
    router = SourceRouter(GEMINI_API_KEY)
    gap_detector = GapDetector(GEMINI_API_KEY, supabase)
    
    # Get gaps and route them
    log("Analyzing Topic Gaps (AI)...")
    try:
        gaps = gap_detector.detect_gaps()
    except Exception as e:
        log(f"Gap Detection skipped ({e})")
        gaps = {"missing_topics": []}

    print("DEBUG: Setting discovery_queue")
    discovery_queue = [(TARGET_URL, ["Root"])]
    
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
                    # First, check if we've seen this URL and if content has changed
                    existing_state = supabase.table('crawl_state').select('content_hash').eq('url', url).execute()
                    
                    if data:
                        current_hash = data.get('hash')
                        
                        # --- RESILIENCE CHECK ---
                        mem_res = supabase.table('crawl_state').select('content_hash, failure_count').eq('url', url).execute()
                        mem = mem_res.data[0] if mem_res.data else {}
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
                        transformed = ai_transformer.transform_content(data['title'], data['content'])
                        time.sleep(1) # Polite delay

                    if transformed:
                        # --- STRICT CONCEPT CHECK ---
                        if transformed.get('title_en') == "INVALID" or transformed.get('perspective_id') is None or transformed.get('life_stage_id') is None:
                            log(f"Skipped: Article does not fit Sakhi Health concepts")
                            supabase.table('crawl_state').update({
                                'processing_status': 'invalid_content',
                                'last_processed_at': time.strftime('%Y-%m-%dT%H:%M:%S%z')
                            }).eq('url', url).execute()
                            items_processed += 1
                            continue

                        # ... (rest of transformation logic) ...

                        # --- PHASE 1: AI QUALITY REVIEW ---
                        from ai_reviewer import ContentReviewer
                        reviewer = ContentReviewer(GEMINI_API_KEY)
                        
                        review_result = reviewer.review_content(transformed)
                        time.sleep(2) # Polite delay
                        attempts = 1
                        max_attempts = 2
                        
                        while attempts < max_attempts and (review_result.get('quality_score', 0) < 75 or review_result.get('medical_risk') == "HIGH"):
                            log(f"Quality check failed (Score: {review_result.get('quality_score')}, Risk: {review_result.get('medical_risk')}). Regenerating... (Attempt {attempts+1})")
                            transformed = ai_transformer.transform_content(data['title'], data['content'])
                            if not transformed: break
                            review_result = reviewer.review_content(transformed)
                            attempts += 1
                        
                        log("DEBUG: Review complete. Calculating slug...")
                        requires_manual = False
                        if review_result.get('quality_score', 0) < 75 or review_result.get('medical_risk') == "HIGH":
                            log("Content still below quality threshold. Marking for manual review.")
                            requires_manual = True

                        safe_slug = slugify(urlparse(url).path)
                        if not safe_slug: safe_slug = slugify(data['title'])
                        log(f"DEBUG: safe_slug: {safe_slug}")

                        # --- PERSPECTIVE & LIFE STAGE (AI-Driven) ---
                        life_stage = transformed.get('life_stage_id', 1)
                        perspective = transformed.get('perspective_id')
                        
                        # Heuristic Fallback if AI didn't provide it
                        if not perspective:
                            title_search = data['title'].lower()
                            perspective = 1 # Default: Medical
                            if any(x in title_search for x in ['mood', 'feel', 'stress', 'mental', 'emotion', 'relationship']):
                                perspective = 2 # Emotional
                            elif any(x in title_search for x in ['diet', 'eat', 'food', 'nutrition', 'vitamin', 'supplement', 'recipe']):
                                perspective = 3 # Nutritional
                            elif any(x in title_search for x in ['cost', 'money', 'budget', 'finance', 'insurance', 'price']):
                                perspective = 4 # Financial


                        db_row = {
                            'slug': safe_slug,
                            'title': transformed.get('title_en', data['title']),
                            'summary': transformed.get('summary_en', ''),
                            'content': ai_transformer.nuclear_clean(transformed.get('content_en', data['content']), is_post_ai=True),
                            'title_te': transformed.get('title_te', ''),
                            'summary_te': transformed.get('summary_te', ''),
                            'content_te': ai_transformer.nuclear_clean(transformed.get('content_te', ''), is_post_ai=True),
                            'author_name': "Sakhi Medical Review Board",
                            'updated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                            'life_stage_id': life_stage,
                            'perspective_id': perspective,
                            'url': url,
                            'read_time_minutes': max(1, len(transformed.get('content_en', '').split()) // 200),
                            'is_featured': review_result.get('quality_score', 0) >= 95
                        }

                        try:
                            # Upsert Article
                            res = supabase.table('sakhi_knowledge_hub').upsert(db_row, on_conflict='slug').execute()
                            
                            # Update Crawl State (Success)
                            state_row = {
                                'url': url,
                                'content_hash': current_hash,
                                'last_processed_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
                                'processing_status': 'processed',
                                'failure_count': 0, # Reset on success
                                'http_status_code': 200
                            }
                            supabase.table('crawl_state').upsert(state_row, on_conflict='url').execute()

                            stats['articles'] += 1
                            log(f"[SUCCESS] Saved: {db_row['title'][:30]}")
                        except Exception as e:
                            log(f"[ERROR] DB Error: {e}")
                            log("Retrying with minimal payload...")
                            minimal_keys = ['slug', 'title', 'summary', 'content', 'url', 'title_te', 'summary_te', 'content_te']
                            minimal_row = {k:v for k,v in db_row.items() if k in minimal_keys}
                            supabase.table('sakhi_knowledge_hub').upsert(minimal_row, on_conflict='slug').execute()
                            # Even if minimal payload works, mark as failed for tracking purposes
                            new_fail = mem.get('failure_count', 0) + 1
                            supabase.table('crawl_state').update({
                                'processing_status': 'failed',
                                'failure_count': new_fail,
                                'http_status_code': 500 # Internal server error for DB issues
                            }).eq('url', url).execute()
                            stats['errors'] += 1
                    else:
                        # Transformation Failed (Quota or AI Error)
                        new_fail = mem.get('failure_count', 0) + 1
                        supabase.table('crawl_state').update({
                            'processing_status': 'failed',
                            'failure_count': new_fail,
                            'http_status_code': 500 # AI processing failure
                        }).eq('url', url).execute()
                        log(f"Skipped: AI Transformation failed for {url}")
                        stats['errors'] += 1
                    items_processed += 1
                    time.sleep(0.5)
                except Exception as e:
                    log(f"Error on {url}: {e}")
                    # Increment failure on unexpected error
                    new_fail = mem.get('failure_count', 0) + 1
                    supabase.table('crawl_state').upsert({'url': url, 'failure_count': new_fail, 'processing_status': 'failed', 'http_status_code': 500}, on_conflict='url').execute()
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
        run_single_cycle(max_items=20)
    else:
        run_continuous_loop()
