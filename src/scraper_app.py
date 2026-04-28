import streamlit as st
import subprocess
import signal
import os
import time
from supabase import create_client, Client
from dotenv import load_dotenv
from ai_processor import ContentTransformer
from hierarchical_crawler import HierarchicalCrawler
from urllib.parse import urlparse
import sys
import io

# Force UTF-8 encoding for Windows Console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        # Fallback for older python
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# FIX: Force SSL Cert File (Commented out - causing crashes)
# import certifi
# os.environ['SSL_CERT_FILE'] = certifi.where()

# Load credentials
load_dotenv()

# --- UI CONFIG ---
st.set_page_config(page_title="Sakhi Harvest 2.0", page_icon="🧬", layout="wide")

# --- STATE ---
if 'is_scraping' not in st.session_state: st.session_state.is_scraping = False
if 'logs' not in st.session_state: st.session_state.logs = []
if 'stats' not in st.session_state: st.session_state.stats = {'visited': 0, 'articles': 0, 'errors': 0}

PID_FILE = ".automation_pid"

def log(msg):
    st.session_state.logs.append(f"[{time.strftime('%H:%M:%S')}] {msg}")
    if len(st.session_state.logs) > 100: st.session_state.logs.pop(0)

def get_automation_status():
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, 'r') as f:
                pid = int(f.read().strip())
            os.kill(pid, 0)
            return True, pid
        except:
            return False, None
    return False, None

def start_automation():
    if os.path.exists(PID_FILE): return
    import sys
    subprocess.Popen([sys.executable, "src/auto_updater.py"], creationflags=0x00000008, shell=True, close_fds=True)
    time.sleep(1)

def stop_automation():
    _, pid = get_automation_status()
    if pid:
        try: os.kill(pid, signal.SIGTERM)
        except: pass
    if os.path.exists(PID_FILE): os.remove(PID_FILE)

def slugify(text):
    return text.lower().replace(' ', '-').replace("'", "").replace("?", "").replace("/", "-")

# --- MAIN CRAWLER LOOP ---
def run_hierarchical_harvest(start_url, supabase_url, supabase_key, gemini_key):
    if not supabase_url or not supabase_key:
        st.error("Missing DB Credentials")
        return

    try:
        supabase = create_client(supabase_url, supabase_key)
        crawler = HierarchicalCrawler()
        ai = ContentTransformer(gemini_key)
        
        if ai.use_ai: st.toast("✨ AI Powered Mode")
        else: st.toast("🌐 Basic Translation Mode")
        
    except Exception as e:
        st.error(f"Init Error: {e}")
        return

    placeholder = st.empty()
    st.info(f"🚀 Starting Deep Harvest on {start_url}")
    
    # Iterate through the crawler generator
    for item in crawler.discover_hierarchy(start_url):
        if not st.session_state.is_scraping: break
        
        url, kind, path = item
        breadcrumb = " > ".join(path)
        
        st.session_state.stats['visited'] += 1
        
        # UI Feedback
        with placeholder.container():
            c1, c2 = st.columns([3, 1])
            c1.markdown(f"**Current Topic:** `{breadcrumb}`")
            c1.code(url)
            c2.metric("Articles Saved", st.session_state.stats['articles'])
        
        # If it's a potential article, try to extract and process
        if kind == "potential_article":
            data = crawler.extract_content(url)
            if data:
                log(f"📄 Processing: {data['title'][:40]}...")
                
                # --- AI PIPE: Paraphrase -> Translate + CLASSIFY ---
                transformed = ai.transform_content(data['title'], data['content'])
                
                safe_slug = slugify(urlparse(url).path)
                if not safe_slug: safe_slug = slugify(data['title'])

                if transformed:
                    # --- AI Mode Path (High-Fidelity) ---
                    # 1. Generate clean slug from URL
                    from url_utils import clean_url
                    parsed_url = urlparse(url)
                    safe_slug = parsed_url.path.strip('/') or slugify(data['title'])

                    # 2. Map AI output to DB Row
                    db_row = {
                        'slug': safe_slug,
                        'title': transformed.get('title_en', data['title']),
                        'summary': transformed.get('summary_en', ''),
                        'content': ai.nuclear_clean(transformed.get('content_en', data['content']), is_post_ai=True),
                        'title_te': transformed.get('title_te', ''),
                        'summary_te': transformed.get('summary_te', ''),
                        'content_te': ai.nuclear_clean(transformed.get('content_te', ''), is_post_ai=True),
                        'author_name': transformed.get('author_name', "Sakhi Medical Board"),
                        'updated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                        'life_stage_id': transformed.get('life_stage_id', 1),
                        'perspective_id': transformed.get('perspective_id', 1),
                        'url': clean_url(url),
                        'read_time_minutes': transformed.get('read_time_minutes', 5)
                    }
                    
                    try:
                        # Save to Internal Hub
                        supabase.table('sakhi_knowledge_hub').upsert(db_row, on_conflict='slug').execute()
                        
                        # Sync to Public Articles Table
                        public_row = {
                            "title": db_row['title'],
                            "description": db_row['summary'],
                            "content": db_row['content'],
                            "title_te": db_row['title_te'],
                            "description_te": db_row['summary_te'],
                            "content_te": db_row['content_te'],
                            "link": db_row['url'],
                            "source": parsed_url.netloc.replace('www.', ''),
                            "published_at": db_row['updated_at']
                        }
                        supabase.table('articles').upsert(public_row, on_conflict='link').execute()
                        
                        st.session_state.stats['articles'] += 1
                        log(f"✅ Saved: {db_row['title'][:30]}")
                    except Exception as e:
                        st.session_state.stats['errors'] += 1
                        log(f"❌ DB Error: {e}")
                else:
                    log(f"⏩ Skipped (AI/Content Check)")
            else:
                 pass
        
        time.sleep(0.1)

    st.success("Harvest Complete!")
    st.session_state.is_scraping = False

# --- LAYOUT ---
st.title("🧬 Sakhi Deep Harvest 2.0")

with st.sidebar:
    st.header("Settings")
    
    # Load trusted sites from .env
    sites_raw = os.getenv("TRUSTED_SITES", "babycenter.com,who.int,unicef.org,nhs.uk,mayoclinic.org").split(',')
    trusted_sites = [s.strip() for s in sites_raw if s.strip()]
    
    selected_site = st.selectbox("Target Site", trusted_sites, index=0)
    target = st.text_input("Entry Hub URL", value=f"https://www.{selected_site}" if not selected_site.startswith('http') else selected_site)
    
    sb_url = st.text_input("Supabase URL", value=os.getenv("SUPABASE_URL", ""))
    sb_key = st.text_input("Supabase Key", value=os.getenv("SUPABASE_KEY", ""), type="password")
    gemini_key = st.text_input("Gemini API Key", value=os.getenv("GEMINI_API_KEY", ""), type="password")
    
    if st.button("Save Config"):
        with open(".env", "w") as f:
            f.write(f"TARGET_URL={target}\n")
            f.write(f"SUPABASE_URL={sb_url}\n")
            f.write(f"SUPABASE_KEY={sb_key}\n")
            f.write(f"GEMINI_API_KEY={gemini_key}\n")
            f.write(f"TRUSTED_SITES={','.join(trusted_sites)}\n")
        st.toast("Saved!")

c1, c2 = st.columns([2, 1])

with c1:
    is_auto, _ = get_automation_status()
    st.markdown(f"**Background Agent:** {'🟢 RUNNING' if is_auto else '🔴 STOPPED'}")
    
    b1, b2, b3, b4 = st.columns(4)
    if b1.button("▶️ Start Harvest", disabled=st.session_state.is_scraping):
        st.session_state.is_scraping = True
        st.rerun()
    if b2.button("🛑 Stop", disabled=not st.session_state.is_scraping):
        st.session_state.is_scraping = False
        st.rerun()
    if b3.button("🚀 Agent On", disabled=is_auto):
        start_automation()
        st.rerun()
    if b4.button("💀 Agent Off", disabled=not is_auto):
        stop_automation()
        st.rerun()

    if st.session_state.is_scraping:
        run_hierarchical_harvest(target, sb_url, sb_key, os.getenv("GEMINI_API_KEY"))

with c2:
    st.subheader("Logs")
    for l in reversed(st.session_state.logs[-15:]):
        st.caption(l)
