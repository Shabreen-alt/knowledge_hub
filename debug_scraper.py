import os
import requests
import json
import certifi
from bs4 import BeautifulSoup
from supabase import create_client, Client
from urllib.parse import urljoin, urlparse
from dotenv import load_dotenv
from ai_processor import ContentTransformer

# FIX: Force SSL
# os.environ['SSL_CERT_FILE'] = certifi.where()

load_dotenv()

# Config
TARGET_URL = "https://www.babycenter.com/pregnancy" # Root hub
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

print(f"DEBUG: Connecting to {SUPABASE_URL}")

try:
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
    ai_transformer = ContentTransformer(GEMINI_API_KEY)
    print("DEBUG: Clients initialized")
except Exception as e:
    print(f"CRITICAL: Init failed: {e}")
    exit(1)

def clean_text(text):
    # Simplified clean for debug
    return text.strip()

def scrape_content(url):
    print(f"DEBUG: Scraping {url}")
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200: 
            print(f"DEBUG: Status code {response.status_code}")
            return None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        paragraphs = soup.find_all('p')
        text_length = sum(len(p.get_text()) for p in paragraphs)
        print(f"DEBUG: Text length: {text_length}")
        
        if text_length < 500: 
            print("DEBUG: Content too short")
            return None

        title = soup.title.string.strip() if soup.title else "No Title"
        content_text = soup.body.get_text(separator='\n', strip=True)[:2000] # Truncate for debug
        
        return {'url': url, 'title': title, 'content': content_text}
    except Exception as e:
        print(f"DEBUG: Scrape error: {e}")
        return None



def run_debug():
    # --- LINK DISCOVERY DEBUG ---
    print("DEBUG: Checking for links...")
    base_domain = urlparse(TARGET_URL).netloc
    found_links = []
    
    soup = BeautifulSoup(requests.get(TARGET_URL).content, 'html.parser') # Re-fetch to be sure or reuse if structured better
    for link in soup.find_all('a', href=True):
        href = link['href']
        full_url = urljoin(TARGET_URL, href)
        
        # Simple validation check from scraper_app
        parsed = urlparse(full_url)
        is_domain = bool(parsed.netloc) and base_domain in parsed.netloc
        if not is_domain: continue
        
        found_links.append(full_url)

    print(f"DEBUG: Found {len(found_links)} internal links.")
    if found_links:
        print(f"DEBUG: First 5 links: {found_links[:5]}")
        
        # Pick the first "real" looking article link to test scrape
        candidates = []
        for l in found_links:
             if ('/pregnancy/' in l or '/getting-pregnant/' in l) and len(l) > len(TARGET_URL) + 15: # Heuristic
                 candidates.append(l)
        
        print(f"DEBUG: Found {len(candidates)} candidates.")
        
        raw_data = None
        for test_link in candidates[:10]: # Try up to 10
            print(f"DEBUG: Testing deep scrape on: {test_link}")
            raw_data = scrape_content(test_link)
            if raw_data:
                break
        
        if not raw_data:
             print("DEBUG: No suitable article found in batch.")
             return
    else:
        print("DEBUG: No links found at all.")
        return

    if not raw_data:
        print("DEBUG: No raw data found.")
        return

    print(f"DEBUG: Found '{raw_data['title']}'")
    
    path = urlparse(TARGET_URL).path
    slug = path.lower().replace('/', '-').strip('-')
    if not slug: slug = "debug-slug-fallback"
    
    print(f"DEBUG: Generated slug: {slug}")

    db_row = {}
    
    # Try logic from scraper_app
    if ai_transformer:
        print("DEBUG: ContentTransformer exists")
        # For debug, we will force offline fallback inside transformer if needed, 
        # or just assume it returns something.
        try:
             # Manually construct what transformer would return to isolate DB issue
            transformed = {
                "title_en": raw_data['title'],
                "summary_en": "Debug Summary",
                "content_en": raw_data['content'],
                "title_te": "Debug Telugu Title",
                "summary_te": "Debug Telugu Summary",
                "content_te": "Debug Telugu Content",
            }
            # Or actually call it if you want to test AI:
            # transformed = ai_transformer.transform_content(raw_data['title'], raw_data['content'])

            if transformed:
                db_row = {
                    'slug': slug,
                    'title': transformed['title_en'],
                    'summary': transformed['summary_en'],
                    'content': transformed['content_en'],
                    'title_te': transformed['title_te'],
                    'summary_te': transformed['summary_te'], # Check this field name!
                    'content_te': transformed['content_te'],
                    'url': raw_data['url'],
                }
        except Exception as e:
            print(f"DEBUG: Transform error: {e}")

    else:
        print("DEBUG: No AI Transformer")

    if not db_row:
        print("DEBUG: Using RAW data")
        db_row = {
            'slug': slug,
            'title': raw_data['title'],
            'summary': "Raw Content",
            'content': raw_data['content'],
            'url': raw_data['url'],
            'title_te': None,
            'summary_te': None, 
            'content_te': None
        }

    print("DEBUG: Payload to insert:")
    print(json.dumps(db_row, indent=2))

    try:
        data = supabase.table('sakhi_knowledge_hub').upsert(db_row, on_conflict='slug').execute()
        print("✅ DEBUG: Insert SUCCESS!")
        print(data.data)
    except Exception as e:
        print(f"❌ DEBUG: Insert FAILED: {e}")

if __name__ == "__main__":
    run_debug()
