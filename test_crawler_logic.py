from hierarchical_crawler import HierarchicalCrawler
from urllib.parse import urlparse
import certifi
import os

# os.environ['SSL_CERT_FILE'] = certifi.where()

print("Initializing Crawler...")
crawler = HierarchicalCrawler()

print("Starting discovery on babycenter.com/pregnancy...")
count = 0
try:
    for item in crawler.discover_hierarchy("https://www.babycenter.com/pregnancy"):
        url, kind, path = item
        breadcrumb = " > ".join(path)
        print(f"[{kind}] {breadcrumb} -> {url}")
        
        if kind == "potential_article":
            print(f"   extracting: {url}")
            data = crawler.extract_content(url)
            if data:
                print(f"   ✅ Extracted Title: {data['title']}")
                print(f"   Length: {len(data['content'])}")
            else:
                print("   ❌ Extraction failed or too short")
        
        count += 1
        if count >= 3:
            print("🛑 limit reached for test")
            break
except Exception as e:
    print(f"Error: {e}")
