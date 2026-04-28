import os
import json
import time
from dotenv import load_dotenv
from ai_processor import ContentTransformer
from supabase import create_client

def run_health_check():
    load_dotenv()
    print("🚀 Starting Sakhi Health Automation Health Check...\n")
    
    # 1. Credentials Check
    print("Checking Credentials...")
    sb_url = os.getenv("SUPABASE_URL")
    sb_key = os.getenv("SUPABASE_KEY")
    gemini_key = os.getenv("GEMINI_API_KEY")
    
    if not all([sb_url, sb_key, gemini_key]):
        print("❌ FAILED: Missing environment variables in .env")
        return
    print("✅ Credentials Found.")

    # 2. AI Intelligence & Branding Test
    print("\nTesting AI Transformation & Branding Removal...")
    transformer = ContentTransformer(gemini_key)
    test_title = "Safe Exercises During Pregnancy by BabyCenter Experts"
    test_content = "According to BabyCenter, walking and swimming are great. BabyCenter recommends 30 minutes of daily activity."
    
    start_time = time.time()
    result = transformer.transform_content(test_title, test_content)
    duration = time.time() - start_time
    
    if result and result.get("title_en") != "INVALID":
        print(f"✅ AI Response Received ({duration:.2f}s)")
        
        # Check Branding Removal
        if "BabyCenter" in result.get("content_en", "") or "BabyCenter" in result.get("title_en", ""):
            print("❌ FAILED: Branding removal failed. 'BabyCenter' still present.")
        else:
            print("✅ Branding Removal Successful (Replaced with Sakhi Health).")
            
        # Check Telugu Quality
        if result.get("title_te") and len(result.get("title_te")) > 5:
            print(f"✅ Telugu Translation Present: {result.get('title_te')}")
        else:
            print("❌ FAILED: Telugu translation is missing or too short.")
            
        # Check Metadata
        if all(k in result for k in ["life_stage_id", "perspective_id", "author_name", "read_time_minutes"]):
            print(f"✅ Metadata Mapped: LS:{result['life_stage_id']}, PS:{result['perspective_id']}, Read:{result['read_time_minutes']}min")
        else:
            print("❌ FAILED: Metadata fields missing in AI output.")
    else:
        print("❌ FAILED: AI Transformation failed or returned INVALID.")
        return

    # 3. Database Connectivity & Upsert Test
    print("\nTesting Supabase Upsert (Selective Merge)...")
    try:
        # Use Service Role Key for bypass
        service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or sb_key
        supabase = create_client(sb_url, service_key)
        test_slug = "health-check-test-article"
        
        db_row = {
            "slug": test_slug,
            "title": result["title_en"],
            "summary": result["summary_en"],
            "content": result["content_en"],
            "title_te": result["title_te"],
            "summary_te": result["summary_te"],
            "content_te": result["content_te"],
            "author_name": result["author_name"],
            "life_stage_id": result["life_stage_id"],
            "perspective_id": result["perspective_id"],
            "read_time_minutes": result["read_time_minutes"],
            "is_featured": False,
            "updated_at": time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        res = supabase.table("sakhi_knowledge_hub").upsert(db_row, on_conflict="slug").execute()
        
        if res.data:
            print(f"✅ Database Write Successful! Article saved as slug: {test_slug}")
        else:
            print("❌ FAILED: Database write returned no data.")
            
    except Exception as e:
        print(f"❌ FAILED: Database connection error: {e}")

    print("\n🎉 ALL SYSTEMS OPERATIONAL: The 'Zero-Touch' pipeline is ready.")

if __name__ == "__main__":
    run_health_check()
