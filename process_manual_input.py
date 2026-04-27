import os
import json
from ai_processor import ContentTransformer
from supabase import create_client
from dotenv import load_dotenv

def process_manual_content(title, content):
    load_dotenv(override=True)
    transformer = ContentTransformer(os.getenv("GEMINI_API_KEY"))
    
    print(f"Transforming: {title}...")
    result = transformer.transform_content(title, content)
    
    if result and result.get("title_en") != "INVALID":
        sb_url = os.getenv("SUPABASE_URL")
        sb_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        supabase = create_client(sb_url, sb_key)
        
        from slugify import slugify
        safe_slug = slugify(result["title_en"])
        
        db_row = {
            "slug": safe_slug,
            "title": result["title_en"],
            "summary": result["summary_en"],
            "content": result["content_en"],
            "title_te": result["title_te"],
            "summary_te": result["summary_te"],
            "content_te": result["content_te"],
            "author_name": result.get("author_name", "Sakhi Medical Board"),
            "life_stage_id": result.get("life_stage_id", 2), # Pregnancy
            "perspective_id": result.get("perspective_id", 1),
            "read_time_minutes": result.get("read_time_minutes", 5),
            "is_featured": False
        }
        
        res = supabase.table("sakhi_knowledge_hub").upsert(db_row, on_conflict="slug").execute()
        print(f"\nSUCCESS: Article '{result['title_en']}' saved to Supabase.")
        print(f"Telugu Title: {result['title_te']}")
    else:
        print("FAILED: AI Transformation failed. Check if the API key is valid for Gemini 2.0 Flash.")

if __name__ == "__main__":
    article_title = "Bleeding During Pregnancy"
    article_text = """Bleeding during pregnancy is common, especially in the first trimester. While it is often not a cause for concern, it can sometimes signal a serious condition. Understanding the causes and knowing when to seek medical care helps protect both you and your baby. Up to 25% of women experience some bleeding during the first 12 weeks of pregnancy. Many go on to have healthy pregnancies. Spotting vs. Heavy Bleeding: Light spotting is usually harmless. However, heavy bleeding that soaks through a pad is not normal and requires immediate medical attention. Implantation Bleeding: Occurs 6–12 days after conception when the fertilized egg attaches to the uterine lining. It is usually very light and lasts from a few hours to a couple of days. Miscarriage: A major concern in early pregnancy. Bleeding does not always mean miscarriage, especially if an ultrasound shows a heartbeat. Symptoms may include strong lower abdominal cramps and passing tissue. Ectopic Pregnancy: A rare but dangerous condition (about 2% of pregnancies) where the embryo implants outside the uterus, most commonly in the fallopian tube. Symptoms include severe lower abdominal pain, shoulder pain, and lightheadedness. This is a medical emergency. Molar Pregnancy: A rare condition in which abnormal tissue grows instead of a normal fetus. Symptoms may include severe nausea, vomiting, and rapid abdominal growth."""
    
    process_manual_content(article_title, article_text)
