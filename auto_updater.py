import os
import time
import signal
from supabase import create_client, Client
from dotenv import load_dotenv
from ai_processor import ContentTransformer
from hierarchical_crawler import HierarchicalCrawler
from urllib.parse import urlparse
import certifi

# FIX: Force SSL Cert File
os.environ['SSL_CERT_FILE'] = certifi.where()

load_dotenv()

TARGET_URL = os.getenv("TARGET_URL", "https://www.babycenter.com/pregnancy")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
PID_FILE = ".automation_pid"

if not SUPABASE_URL or not SUPABASE_KEY or not GEMINI_API_KEY:
    print("❌ Critical Error: Missing Credentials")
    exit(1)

# Connect to DB & AI
try:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
    ai_transformer = ContentTransformer(GEMINI_API_KEY)
except Exception as e:
    print(f"Init Error: {e}")
    exit(1)

def log(msg):
    entry = f"[{time.strftime('%Y-%m-%d %X')}] {msg}"
    print(entry)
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

def run_continuous_loop():
    save_pid()
    log("🔵 Deep Hierarchical Agent Started")
    
    crawler = HierarchicalCrawler()
    
    try:
        while True:
            log(f"🚀 Starting cycle: {TARGET_URL}")
            stats = {'articles': 0, 'errors': 0}
            
            # Use the generator from HierarchicalCrawler
            # Limiting to a reasonable number of items per cycle to avoid memory issues or endless loops if site is huge
            # For "continuous", we might want to run until exhaustion then sleep.
            
            items_processed = 0
            MAX_ITEMS_PER_CYCLE = 200 # Safety limit per cycle
            
            for item in crawler.discover_hierarchy(TARGET_URL):
                if items_processed >= MAX_ITEMS_PER_CYCLE:
                    log("⚠️ Reached cycle limit. Pausing...")
                    break
                    
                url, kind, path = item
                
                if kind == "potential_article":
                    try:
                        data = crawler.extract_content(url)
                        if data:
                            log(f"🧠 Processing: {data['title'][:40]}...")
                            transformed = ai_transformer.transform_content(data['title'], data['content'])
                            
                            if transformed:
                                safe_slug = slugify(urlparse(url).path)
                                if not safe_slug: safe_slug = slugify(data['title'])
                                
                                # --- SMART METADATA & CLEANING ---
                                title_search = data['title'].lower()
                                perspective = 1
                                if any(x in title_search for x in ['sex', 'mood', 'feeling', 'relationship', 'partner', 'stress', 'mental', 'emotional', 'love', 'baby name', 'marriage']):
                                    perspective = 2
                                elif any(x in title_search for x in ['diet', 'eat', 'food', 'nutrition', 'vitamin', 'nutrient', 'supplement', 'recipe', 'weight']):
                                    perspective = 3
                                elif any(x in title_search for x in ['cost', 'money', 'budget', 'finance', 'insurance', 'price', 'buy', 'calculator']):
                                    perspective = 4

                                life_stage = transformed.get('life_stage_id', 1)

                                db_row = {
                                    'slug': safe_slug,
                                    'title': transformed['title_en'],
                                    'summary': transformed['summary_en'],
                                    'content': ai_transformer.nuclear_clean(transformed['content_en'], is_post_ai=True),
                                    'title_te': transformed['title_te'],
                                    'summary_te': transformed['summary_te'],
                                    'content_te': ai_transformer.nuclear_clean(transformed['content_te'], is_post_ai=True),
                                    'author_name': "Authorised by Doctors",
                                    'updated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                                    'life_stage_id': life_stage,
                                    'perspective_id': perspective
                                }
                                
                                try:
                                    supabase.table('sakhi_knowledge_hub').upsert(db_row, on_conflict='slug').execute()
                                    stats['articles'] += 1
                                    log(f"✅ Saved: {db_row['title'][:30]}")
                                except Exception as e:
                                    log(f"❌ DB Error: {e}")
                                    # Fallback
                                    if "does not exist" in str(e):
                                        log("⚠️ Retrying with minimal payload...")
                                        minimal_row = {k:v for k,v in db_row.items() if k in ['slug', 'title', 'summary', 'content', 'url']}
                                        supabase.table('sakhi_knowledge_hub').upsert(minimal_row, on_conflict='slug').execute()
                            else:
                                log(f"⏩ Skipped (AI Check Failed)")
                    except Exception as e:
                        stats['errors'] += 1
                        log(f"❌ Error on {url}: {e}")
                
                items_processed += 1
                time.sleep(1) # Gentle pace

            log(f"💤 Cycle Done. Added {stats['articles']} articles. Sleeping 30 mins...")
            time.sleep(1800) 

    except KeyboardInterrupt:
        log("🔴 Agent Stopped")
    finally:
        cleanup_pid()

if __name__ == "__main__":
    run_continuous_loop()
