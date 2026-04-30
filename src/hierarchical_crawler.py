import requests
import time
import re
import os
import logging
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("StrictCrawler")

class HierarchicalCrawler:
    def __init__(self, base_domain=None, max_depth=3, delay=1.0):
        # Configure logging and environment
        load_dotenv(override=True)
        self.max_depth = max_depth
        self.delay = delay
        self.visited = set()
        self.to_visit = []
        if base_domain:
            self.to_visit.append((base_domain, 0))
        self.articles = set()
        
        # --- STRICT DOMAIN LOCK ---
        sites_raw = os.getenv("TRUSTED_SITES", "").split(',')
        self.allowed_domains = [s.strip().lower().replace("www.", "") for s in sites_raw if s.strip()]
        self.base_domain = base_domain.lower() if base_domain else (self.allowed_domains[0] if self.allowed_domains else "")
        
        # --- BLACKLIST ---
        self.blacklist = [
            'baby-names', 'baby-name', 'names', 'shop', 'store', 
            'community', 'forum', 'login', 'account', 'cart', 'checkout',
            'terms', 'condition', 'privacy', 'policy', 'cookie', 'legal',
            'disclaimer', 'about-us', 'contact', 'help', 'support', 'faq'
        ]
        self.headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        
        # Initialize Supabase
        from supabase import create_client, Client
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_KEY")
        self.supabase: Client = create_client(url, key)

    def is_valid_url(self, url):
        """Strict Domain Lock & Content Blacklist"""
        try:
            parsed = urlparse(url)
            if not parsed.netloc: return False
            
            domain = parsed.netloc.lower().replace("www.", "")
            
            # 1. Domain Lock
            if domain not in self.allowed_domains:
                return False
                
            # 2. Blacklist Check
            if any(p in url.lower() for p in self.blacklist):
                return False
                
            # 3. Path Sanitation (Ignore non-HTML)
            path = parsed.path.lower()
            if any(ext in path for ext in ['.pdf', '.jpg', '.png', '.zip', '.exe', '.mp4']):
                return False
                
            return True
        except:
            return False

    def check_memory(self, url):
        """Check crawl_state for failure count and status"""
        try:
            res = self.supabase.table('crawl_state').select('failure_count, processing_status').eq('url', url).execute()
            if res.data:
                item = res.data[0]
                if item.get('failure_count', 0) >= 3:
                    return "skip_failed"
                if item.get('processing_status') == 'processed':
                    return "skip_done"
            return "ok"
        except:
            return "ok"

    def mark_status(self, url, status, http_code=None):
        """Update processing_status in crawl_state"""
        try:
            row = {
                'url': url,
                'processing_status': status,
                'last_processed_at': time.strftime('%Y-%m-%dT%H:%M:%S%z')
            }
            if http_code: row['http_status_code'] = http_code
            self.supabase.table('crawl_state').upsert(row, on_conflict='url').execute()
        except:
            pass

    def get_soup(self, url):
        try:
            resp = requests.get(url, headers=self.headers, timeout=30, allow_redirects=True)
            
            # Check for redirect to untrusted domain
            final_url = resp.url
            if not self.is_valid_url(final_url):
                logger.warning(f"Blocked: External redirect detected to {final_url}")
                self.mark_status(url, 'failed', resp.status_code)
                return None

            if resp.status_code == 200:
                return BeautifulSoup(resp.text, 'html.parser')
            else:
                self.mark_status(url, 'failed', resp.status_code)
        except Exception as e:
            logger.error(f"Error fetching {url[:60]}: {e}")
            self.mark_status(url, 'failed')
        return None

    def discover_hierarchy(self, start_url):
        """Generates a stream of (url, type, context_path) tuples."""
        queue = [(start_url, ["Root"])] 
        
        while queue:
            current_url, path = queue.pop(0)
            if current_url in self.visited: continue
            
            # Memory Check
            mem = self.check_memory(current_url)
            if mem != "ok":
                logger.info(f"Skipping {current_url[:50]} (Reason: {mem})")
                self.visited.add(current_url)
                continue

            self.visited.add(current_url)
            self.mark_status(current_url, 'pending')
            
            soup = self.get_soup(current_url)
            if not soup: continue
            
            print(f"Discovered: {current_url[:60]}...")
            yield (current_url, "potential_article", path)

            # Discover Sub-links
            for link in soup.find_all('a', href=True):
                href = link['href']
                full_url = urljoin(current_url, href)
                
                if not self.is_valid_url(full_url): continue
                if full_url in self.visited: continue

                text = link.get_text().strip()[:30]
                new_path = path + [text]
                queue.append((full_url, new_path))
            
            time.sleep(self.delay)

    def get_content_hash(self, text):
        import hashlib
        return hashlib.sha256(text.encode('utf-8')).hexdigest()

    def extract_from_html(self, html, url="Unknown"):
        """Extracts content from raw HTML string."""
        soup = BeautifulSoup(html, 'html.parser')
        return self._extract_from_soup(soup, url)

    def extract_content(self, url):
        soup = self.get_soup(url)
        if not soup: return None
        return self._extract_from_soup(soup, url)

    def _extract_from_soup(self, soup, url):
        # Check title and content availability
        raw_title = soup.title.string.strip() if soup.title else "No Title"
        # Clean Title (Remove only branding suffix, keep content like 'Pregnancy')
        title = raw_title.replace(" | BabyCenter", "").replace(" - BabyCenter", "").replace("BabyCenter", "").strip()
        
        # Content candidates
        content_candidates = [
            soup.find('div', class_='article-body'),
            soup.find('article'),
            soup.find('div', class_='content'),
            soup.find('main')
        ]
        
        content_text = ""
        for candidate in content_candidates:
            if candidate:
                # IMPROVED MEDIA HANDLING: Capture deep context for videos/images
                media_context = []
                # Look for video/img containers that might have captions
                for container in candidate.find_all(['figure', 'div'], class_=re.compile(r'video|image|media', re.I)):
                    caption = container.find(['figcaption', 'p', 'span'], class_=re.compile(r'caption|title|desc', re.I))
                    if caption:
                        text_cap = caption.get_text().strip()
                        if len(text_cap) > 10:
                            media_context.append(f"[Video/Image Context: {text_cap}]")
                
                # Fallback to direct tags if no container was found
                for img in candidate.find_all(['img', 'video', 'picture']):
                    alt = img.get('alt') or img.get('title') or img.get('data-title')
                    if alt and len(alt) > 5 and not any(alt in m for m in media_context):
                        media_context.append(f"[Media Description: {alt}]")
                    # Now safe to decompose after capturing the context
                    img.decompose()
                
                junk_selectors = [
                    'script', 'style', 'iframe', 'button', 'aside', 'nav', 'form', 
                    'input', 'footer', '.ad-', '.social', '.share', '.promo', 
                    '.related', '.sidebar', '.widget', '.tools', '.community', 
                    '.breadcrumb', '.author-bio', '.citations', '.references',
                    '.helpful-container', '.engagement', '.in-this-article',
                    '.toc', '.table-of-contents'
                ]
                for selector in junk_selectors:
                    for tag in candidate.select(selector):
                        tag.decompose()
                
                # Defensive check for candidate
                if not candidate: continue
                
                # REFINED LINK HANDLING: Decompose almost all links to avoid citation noise
                for tag in candidate.find_all('a'):
                    if not tag: continue
                    link_text = tag.get_text().strip().lower()
                    # Decompose if it looks like a junk link or a reference
                    if any(x in link_text for x in ['opens a new window', 'read more', 'click here', '[', 'source', 'accessed']):
                        tag.decompose()
                    elif any(x in tag.get('href', '').lower() for x in ['facebook', 'twitter', 'instagram', 'pinterest', 'mailto:']):
                        tag.decompose()
                    else:
                        # For health content, keep text but definitely kill the link
                        tag.unwrap() 

                # Process classes and IDs aggressively with defensive checks
                for tag in candidate.find_all(True):
                    if not tag: continue
                    
                    try:
                        # Get class/ID safely
                        classes_list = tag.get('class', [])
                        classes = " ".join(classes_list).lower() if isinstance(classes_list, list) else str(classes_list).lower()
                        
                        if any(x in classes for x in ['ad-', 'banner', 'social', 'share', 'promo', 'related', 'sidebar', 'widget', 'author', 'bio', 'credit', 'ref-', 'citation', 'helpful', 'engagement']):
                            tag.decompose()
                            continue
                            
                        ids = str(tag.get('id', '')).lower()
                        if any(x in ids for x in ['sidebar', 'footer', 'nav', 'tools', 'related', 'promo', 'ad-', 'social', 'helpful']):
                            tag.decompose()
                            continue
                    except (AttributeError, TypeError):
                        # Some elements might not have attrs or get() if they are malformed
                        continue

                text = candidate.get_text(separator='\n', strip=True)
                
                # Prepend media context if found
                if media_context:
                    text = "VISUAL AIDS INCLUDED IN ORIGINAL:\n" + "\n".join(media_context[:3]) + "\n\n" + text
                
                # --- NUCLEAR CLEAN: Remove specific junk phrases ---
                lines = text.split('\n')
                clean_lines = []
                junk_patterns = [
                    r'Medically reviewed by', r'Written by', r'Published on', 
                    r'lb', r'kg', r'ft', r'in', r'cm', r'weight', r'height',
                    r'See image', r'Photo credit', r'Credit:', r'Accessed', 
                    r'\[.*?\]', r'\(.*?(image|photo|video).*?\)', r'\|',
                    r'\b\d{1,2}\s+(weeks|months|years|days)\b', # Remove '4 weeks' etc if isolated
                    r'Sakhi Health Team', r'Editorial Team'
                ]
                
                for line in lines:
                    line = line.strip()
                    if not line: continue
                    # Skip lines that match junk patterns or are too short/weird
                    if any(re.search(p, line, re.IGNORECASE) for p in junk_patterns):
                        continue
                    if len(line) < 5: continue # Skip tiny fragments
                    clean_lines.append(line)
                
                clean_text = "\n".join(clean_lines)
                
                # Basic branding replacement
                clean_text = clean_text.replace("BabyCenter", "Sakhi Health").replace("babycenter", "Sakhi Health")
                
                # STRICT CONTENT GUARD: Reject articles with less than 500 characters of CLEAN text
                if len(clean_text) > 500: 
                    content_text = clean_text
                    break
                else:
                    logger.warning(f"Skipping {url[:50]}: Clean content too thin ({len(clean_text)} chars)")
        
        if not content_text or len(content_text) < 500: 
            return None

        return {
            'url': url,
            'title': title,
            'content': content_text,
            'hash': self.get_content_hash(content_text)
        }
