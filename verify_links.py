import os
import requests
from supabase import create_client
from dotenv import load_dotenv

load_dotenv(override=True)
s = create_client(os.getenv('SUPABASE_URL'), os.getenv('SUPABASE_SERVICE_ROLE_KEY'))
res = s.table('articles').select('id, title, link').execute()

print(f"Checking {len(res.data)} links for 404 errors...")
dead_links = 0

for r in res.data:
    url = r['link']
    try:
        resp = requests.head(url, timeout=10, allow_redirects=True)
        if resp.status_code >= 400:
            print(f"DEAD LINK ({resp.status_code}): {r['title'][:40]}")
            print(f"  URL: {url}")
            dead_links += 1
            # Optional: s.table('articles').delete().eq('id', r['id']).execute()
    except Exception as e:
        print(f"CONNECTION ERROR: {r['title'][:40]} -> {e}")
        dead_links += 1

print(f"Finished. Found {dead_links} dead or broken links.")
