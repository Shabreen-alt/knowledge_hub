from hierarchical_crawler import HierarchicalCrawler
from ai_processor import ContentTransformer
import requests

def final_logic_test():
    crawler = HierarchicalCrawler()
    # Updated URL for Implantation Bleeding
    url = "https://www.babycenter.com/pregnancy/your-body/implantation-bleeding_1135"
    
    print(f"--- 🌐 TESTING: {url} ---")
    data = crawler.extract_content(url)
    if not data:
        print("❌ Crawler returned None (might be 404/Connection)")
        return

    content = data['content']
    print(f"✅ Extracted Depth: {len(content)} chars")
    
    # Check for "Mayo Clinic" or "ACOG" in text if they didn't break it
    # We moved them to skip list, so they shouldn't trigger a break.
    print(f"🛠️ Content snippet (Middle):")
    mid = len(content) // 2
    print(content[mid:mid+500])
    
    if len(content) > 1000:
        print("\n🎉 SUCCESS: Extraction depth looks solid.")
    else:
        print("\n❌ FAILURE: Extraction is still too short.")

if __name__ == "__main__":
    final_logic_test()
