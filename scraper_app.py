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
    subprocess.Popen([sys.executable, "auto_updater.py"], creationflags=0x00000008, shell=True, close_fds=True)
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
                    # --- SMART METADATA MAPPING ---
                    # 1. Start with AI detection
                    life_stage = transformed.get('life_stage_id')
                    perspective = transformed.get('perspective_id')
                    reasoning = transformed.get('classification_reasoning', "")
                    
                    # 2. REFINED FALLBACK (Title Signal Priority)
                    # We check TITLE first because it's the most accurate indicator
                    title_search = data['title'].lower()
                    
                    # Highest priority: Emotional/Relationships (2)
                    if any(x in title_search for x in ['sex', 'mood', 'feeling', 'relationship', 'partner', 'stress', 'mental', 'emotional', 'love', 'baby name', 'marriage']):
                        perspective = 2
                    # Priority 2: Nutritional (3)
                    elif any(x in title_search for x in ['diet', 'eat', 'food', 'nutrition', 'vitamin', 'nutrient', 'supplement', 'recipe', 'weight']):
                        perspective = 3
                    # Priority 3: Financial (4)
                    elif any(x in title_search for x in ['cost', 'money', 'budget', 'finance', 'insurance', 'price', 'buy', 'calculator']):
                        perspective = 4
                    # Default: Medical (1) - but check if it's broad
                    elif not perspective or perspective == 1:
                        # Strip "medically reviewed" noise before searching body
                        body_search = data['content'].lower().replace("medically reviewed", "").replace("medical review", "")
                        
                        if any(x in body_search for x in ['relationship', 'emotional', 'mental health']):
                            perspective = 2
                        elif any(x in body_search for x in ['nutrition', 'vitamins', 'supplement']):
                            perspective = 3
                        elif any(x in body_search for x in ['doctor', 'physician', 'hospital', 'clinic', 'symptom', 'condition', 'treatment', 'pain']):
                            perspective = 1
                        else:
                            perspective = perspective if perspective else 1

                    # Life Stage Fallback
                    if not life_stage or life_stage == 1:
                        if any(x in title_search for x in ['getting pregnant', 'ovulation', 'fertility', 'conceive']):
                            life_stage = 1
                        elif any(x in title_search for x in ['pregnancy', 'pregnant', 'trimester', 'week', 'due date', 'labor', 'fetal']):
                            life_stage = 2
                        elif any(x in title_search for x in ['postpartum', 'after birth', 'recovery']):
                            life_stage = 3
                        elif any(x in title_search for x in ['newborn', 'infant', 'baby care', 'diaper', 'breastfeeding']):
                            life_stage = 4
                        elif any(x in title_search for x in ['toddler', 'early parenting', 'behavior']):
                            life_stage = 5
                        else:
                            life_stage = life_stage if life_stage else 1

                    # Ensure integer
                    try: life_stage = int(life_stage)
                    except: life_stage = 1
                    try: perspective = int(perspective)
                    except: perspective = 1

                    # FILTER: Skip Generic Hub Pages
                    skip_titles = ['pregnancy', 'getting pregnant', 'baby', 'parenting', 'pregnancy week by week']
                    clean_title_check = transformed['title_en'].strip().lower()
                    
                    if clean_title_check in skip_titles or len(clean_title_check.split()) < 3:
                        log(f"⚠️ Skipping Hub/Short Page: {clean_title_check}")
                        continue

                    # Ensuring absolute cleanliness before DB
                    db_row = {
                        'slug': safe_slug,
                        'title': transformed['title_en'],
                        'summary': transformed['summary_en'],
                        'content': ai.nuclear_clean(transformed['content_en'], is_post_ai=True),
                        'title_te': transformed['title_te'],
                        'summary_te': transformed['summary_te'],
                        'content_te': ai.nuclear_clean(transformed['content_te'], is_post_ai=True),
                        'author_name': "Authorised by Doctors",
                        'updated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                        'life_stage_id': life_stage,
                        'perspective_id': perspective
                    }
                    
                    try:
                        supabase.table('sakhi_knowledge_hub').upsert(db_row, on_conflict='slug').execute()
                        st.session_state.stats['articles'] += 1
                        log(f"✅ Saved (LS:{life_stage}, P:{perspective}): {db_row['title'][:30]}")
                        if reasoning: log(f"🧠 Reason: {reasoning[:80]}...")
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
    target = st.text_input("Entry Hub", value=os.getenv("TARGET_URL", "https://www.babycenter.com/pregnancy"))
    sb_url = st.text_input("Supabase URL", value=os.getenv("SUPABASE_URL", ""))
    sb_key = st.text_input("Supabase Key", value=os.getenv("SUPABASE_KEY", ""), type="password")
    # API settings managed internally
    
    if st.button("Save Config"):
        with open(".env", "w") as f:
            f.write(f"TARGET_URL={target}\n")
            f.write(f"SUPABASE_URL={sb_url}\n")
            f.write(f"SUPABASE_KEY={sb_key}\n")
            # Preserve internal key
            gem = os.getenv("GEMINI_API_KEY", "")
            if gem: f.write(f"GEMINI_API_KEY={gem}\n")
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
