import requests
import time
import re
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

class HierarchicalCrawler:
    def __init__(self, base_domain="www.babycenter.com"):
        self.base_domain = base_domain
        self.visited = set()
        self.video_patterns = ['/video/', '-class-', 'childbirth-class']
        self.headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}

    def is_valid_url(self, url):
        parsed = urlparse(url)
        if not parsed.netloc: return False
        if self.base_domain not in parsed.netloc: return False
        if any(p in url.lower() for p in self.video_patterns): return False
        if any(x in url.lower() for x in ['login', 'signup', 'register', 'search', 'advertisement', 'shopping-cart']): return False
        return True

    def get_soup(self, url):
        try:
            resp = requests.get(url, headers=self.headers, timeout=10)
            if resp.status_code == 200:
                return BeautifulSoup(resp.text, 'html.parser')
        except Exception as e:
            print(f"Error fetching {url}: {e}")
        return None

    def discover_hierarchy(self, start_url):
        """
        Generates a stream of (url, type, context_path) tuples.
        context_path is a list of breadcrumbs e.g. ["Pregnancy", "Week by Week", "2 Weeks"]
        """
        queue = [(start_url, ["Root"])] 
        
        while queue:
            current_url, path = queue.pop(0)
            if current_url in self.visited: continue
            self.visited.add(current_url)
            
            soup = self.get_soup(current_url)
            if not soup: continue

            # Yield current page as a candidate to process
            yield (current_url, "potential_article", path)

            # Discover Sub-topics and Articles
            # BabyCenter specific logic: Look for "Topic" lists or "See All" links
            for link in soup.find_all('a', href=True):
                href = link['href']
                full_url = urljoin(current_url, href)
                
                if not self.is_valid_url(full_url): continue
                if full_url in self.visited: continue

                text = link.get_text().strip()
                
                # Heuristics for traversal
                # 1. Drill down into "See all" or "Weeks" or known categories
                is_subtopic = any(x in text.lower() for x in ['week', 'trimester', 'topic', 'see all', 'guide'])
                
                # 2. If it looks like an article (long path), add to queue but maybe prioritize differently?
                # For this simple implementation, we just BFS everything within the domain/path constraints
                
                # We want to stay within relevant sections
                allowed_sections = ['/pregnancy', '/getting-pregnant', '/baby', '/parenting', '/newborn']
                if not any(section in full_url for section in allowed_sections):
                    continue

                new_path = path + [text[:30]] # Add breadcrumb
                queue.append((full_url, new_path))
            
            time.sleep(0.5) # Polite delay

    def extract_content(self, url):
        soup = self.get_soup(url)
        if not soup: return None
        
        # Validation: Is this actually an article?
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
                # Remove junk tags entirely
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
                
                # Simple extraction: Junk tags are already decomposed above
                text = candidate.get_text(separator='\n', strip=True)
                
                # Basic branding replacement only
                clean_text = text.replace("BabyCenter", "Sakhi Health").replace("babycenter", "Sakhi Health")
                
                if len(clean_text) > 200: 
                    content_text = clean_text
                    break
        
        if not content_text: return None

        return {
            'url': url,
            'title': title,
            'content': content_text
        }
