import os
import time
from dotenv import load_dotenv
from supabase import create_client, Client
from gap_detector import GapDetector

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

def run_gap_analysis():
    print(f"[{time.strftime('%Y-%m-%d %X')}] Starting Weekly Topic Gap Analysis...")
    
    try:
        supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        detector = GapDetector(GEMINI_API_KEY, supabase)
        
        gaps = detector.detect_gaps()
        
        if gaps and gaps.get('missing_topics'):
            print(f"Found {len(gaps['missing_topics'])} gaps:")
            for item in gaps['missing_topics']:
                print(f"   - [{item['priority']}] {item['topic']}: {item['reasoning']}")
                
            # Log to a dedicated file for the dashboard/admin
            with open("gap_analysis_report.json", "w") as f:
                import json
                json.dump(gaps, f, indent=2)
            print("Report saved to gap_analysis_report.json")
        else:
            print("No significant gaps detected.")
            
    except Exception as e:
        print(f"Gap Analysis Failed: {e}")

if __name__ == "__main__":
    run_gap_analysis()
