"""Verify content saved in sakhi_knowledge_hub table."""
import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
sb = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

rows = sb.table("sakhi_knowledge_hub").select("id, slug, title, life_stage_id, perspective_id, title_te").order("id").execute()

print(f"\n📊 Total articles in sakhi_knowledge_hub: {len(rows.data)}\n")
print("-" * 80)

for r in rows.data:
    ls = r.get("life_stage_id", "?")
    ps = r.get("perspective_id", "?")
    title = (r.get("title") or "No Title")[:55]
    has_te = "✅" if r.get("title_te") else "❌"
    print(f"  {r['id']:3d}. [LS:{ls} PS:{ps}] Telugu:{has_te} | {title}")

print("-" * 80)
print(f"✅ Verification complete. {len(rows.data)} articles found.")
