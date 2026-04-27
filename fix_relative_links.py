import os
from supabase import create_client
from dotenv import load_dotenv
from urllib.parse import urlparse

load_dotenv(override=True)
s = create_client(os.getenv('SUPABASE_URL'), os.getenv('SUPABASE_SERVICE_ROLE_KEY'))
res = s.table('articles').select('id, title, link, source').execute()

updated = 0
for r in res.data:
    link = r['link']
    if link.startswith('/'):
        # Fix relative link
        source = r['source']
        if not source or '.' not in source:
            source = "who.int" # Default fallback
            
        base = f"https://{source}" if not source.startswith('http') else source
        new_link = f"{base.rstrip('/')}{link}"
        
        print(f"Fixing relative link: {r['title'][:30]}")
        print(f"  {link} -> {new_link}")
        
        s.table('articles').update({'link': new_link}).eq('id', r['id']).execute()
        updated += 1

print(f"Done! Fixed {updated} relative links.")
