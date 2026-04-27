import os
from supabase import create_client
from dotenv import load_dotenv
load_dotenv(override=True)
s = create_client(os.getenv('SUPABASE_URL'), os.getenv('SUPABASE_SERVICE_ROLE_KEY'))
res = s.table('articles').select('title, link').execute()
for r in res.data:
    print(f"TITLE: {r['title']}")
    print(f"LINK:  [{r['link']}]")
    print("-" * 20)
