import os
from supabase import create_client, Client
from dotenv import load_dotenv

def nuclear_concept_sweep():
    load_dotenv()
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    supabase: Client = create_client(url, key)

    print("🚀 TARGET ACQUIRED: Nuclear Concept Sweep (Strict alignment only)")
    
    # Define valid IDs from production screenshots
    valid_life_stages = [1, 2, 3, 4, 5]
    valid_perspectives = [1, 2, 3, 4]
    
    # Sweep 1: Remove anything with invalid/missing IDs
    # Since Supabase delete doesn't support 'not in' easily in a single high-level call without multiple Filters, 
    # we'll fetch then delete or use raw query if possible. 
    # But to be safe on Windows, we'll fetch then batch delete.
    
    try:
        # Fetch articles that DON'T match valid IDs
        res = supabase.table('sakhi_knowledge_hub').select('id, title, slug, life_stage_id, perspective_id').execute()
        
        if res.data:
            to_delete = []
            junk_keywords = ['baby-name', 'top-names', 'unisex-names', 'boy-names', 'girl-names', 'shopping', 'store']
            
            for item in res.data:
                ls = item.get('life_stage_id')
                ps = item.get('perspective_id')
                slug = item.get('slug', '').lower()
                
                # Check for ID validity
                if ls not in valid_life_stages or ps not in valid_perspectives:
                    print(f"🚮 Flagged: Invalid IDs ({ls}/{ps}) -> {item['slug']}")
                    to_delete.append(item['id'])
                    continue
                
                # Double check for junk keywords that might have slipped in with default IDs
                if any(k in slug for k in junk_keywords):
                    print(f"🚮 Flagged: Junk keyword in slug -> {item['slug']}")
                    to_delete.append(item['id'])
                    continue

            if to_delete:
                print(f"\n🔥 Deleting {len(to_delete)} articles...")
                # Delete in chunks of 50 to avoid URL length issues
                for i in range(0, len(to_delete), 50):
                    chunk = to_delete[i:i + 50]
                    supabase.table('sakhi_knowledge_hub').delete().in_('id', chunk).execute()
                print("✅ Deletion complete.")
            else:
                print("✨ No non-conforming articles found.")
                
    except Exception as e:
        print(f"❌ Error during sweep: {e}")

if __name__ == "__main__":
    nuclear_concept_sweep()
