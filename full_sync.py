import os
import time
from supabase import create_client, Client
from dotenv import load_dotenv
from ai_processor import ContentTransformer
from hierarchical_crawler import HierarchicalCrawler
from slugify import slugify
from urllib.parse import urlparse

def full_sync():
    load_dotenv(override=True)
    
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")
    
    if not url or not key:
        print("Missing credentials.")
        return

    supabase: Client = create_client(url, key)
    transformer = ContentTransformer(gemini_key)
    crawler = HierarchicalCrawler()
    
    print("Fetching articles from 'articles' table...")
    res = supabase.table('articles').select('*').execute()
    
    if not res.data:
        print("No articles found in 'articles' table.")
        return
        
    print(f"Syncing {len(res.data)} articles to sakhi_knowledge_hub...")
    
    for article in res.data:
        link = article.get('link') or article.get('url')
        title = article.get('title')
        
        if not link or not title: continue
        
        print(f"Re-Processing: {title[:40]}...")
        
        try:
            # 1. Get Full Content
            content_data = crawler.extract_content(link)
            raw_content = content_data['content'] if content_data else (article.get('description') or "No content available.")
            
            print(f"  Content Length: {len(raw_content)} chars")
            
            # 2. Transform with AI
            transformed = transformer.transform_content(title, raw_content)
            
            if not transformed:
                print(f"  AI failed, using raw data for {title[:20]}")
                # Fallback to direct mapping
                transformed = {
                    'title_en': title,
                    'summary_en': article.get('description', ''),
                    'content_en': raw_content,
                    'title_te': '',
                    'summary_te': '',
                    'content_te': ''
                }
            
            # 3. Save to sakhi_knowledge_hub
            safe_slug = slugify(urlparse(link).path) or slugify(title)
            if not safe_slug: safe_slug = f"article-{int(time.time())}"
            
            db_row = {
                'slug': safe_slug,
                'title': transformed.get('title_en', title),
                'summary': transformed.get('summary_en', article.get('description', '')),
                'content': transformed.get('content_en', raw_content),
                'title_te': transformed.get('title_te', ''),
                'summary_te': transformed.get('summary_te', ''),
                'content_te': transformed.get('content_te', ''),
                'author_name': "Sakhi Medical Board",
                'updated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                'url': link,
                'published_at': article.get('published_at') or time.strftime('%Y-%m-%d %H:%M:%S')
            }
            
            supabase.table('sakhi_knowledge_hub').upsert(db_row, on_conflict='url').execute()
            print(f"  SUCCESS: {title[:20]}")
            
            # Rate limiting sleep (Conservative to ensure success)
            time.sleep(20)
            
        except Exception as e:
            print(f"  ERROR syncing {title[:20]}: {e}")
            
    print("Full Sync Complete.")

if __name__ == "__main__":
    full_sync()
