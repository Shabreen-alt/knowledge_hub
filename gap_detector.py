import sys
import io
import warnings
warnings.filterwarnings("ignore", category=FutureWarning)

# Force UTF-8 encoding for Windows Console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        # Fallback for older python
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import google.generativeai as genai
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class GapDetector:
    def __init__(self, api_key, supabase_client):
        self.api_key = api_key
        self.supabase = supabase_client
        try:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-2.0-flash')
            self.use_ai = True
            logger.info("Gap Detector: Gemini Activated")
        except Exception as e:
            logger.error(f"Gap Detector Config Error: {e}")
            self.use_ai = False

    def get_existing_topics(self):
        """Fetch all existing article titles to understand current coverage."""
        try:
            response = self.supabase.table('sakhi_knowledge_hub').select('title').execute()
            return [row['title'] for row in response.data] if response.data else []
        except Exception as e:
            logger.error(f"Error fetching existing topics: {e}")
            return []

    def detect_gaps(self):
        """Analyze existing topics and identify missing maternal health topics."""
        if not self.use_ai:
            return {"missing_topics": []}

        existing_topics = self.get_existing_topics()
        topics_str = "\n".join(existing_topics[:200]) # Limit to 200 topics for prompt size
        
        from dotenv import load_dotenv
        import os
        load_dotenv()
        trusted_sites = os.getenv("TRUSTED_SITES", "babycenter.com")

        prompt = f"""
        You are a public health strategist specializing in maternal and child health for India.
        Your goal is to identify gaps in our "Sakhi Health" knowledge hub.

        STRICT RULE: You must ONLY identify topics that can be sourced from these trusted clinical domains:
        {trusted_sites}

        Existing Topics Covered:
        {topics_str}

        Task:
        1. Analyze the list of existing topics.
        2. Identify essential maternal health, pregnancy, postpartum, and newborn care topics that are MISSING or under-represented.
        3. Prioritize them based on clinical importance.
        4. For each gap, suggest a search query RESTRICTED to the trusted sites (e.g., 'site:who.int topic').

        Return ONLY a valid JSON object:
        {{
          "missing_topics": [
            {{ 
              "topic": "Specific Topic Name", 
              "priority": "HIGH|MEDIUM|LOW",
              "reasoning": "Why this is important now",
              "restricted_search_query": "site:some_trusted_domain.org specific topic"
            }}
          ]
        }}
        """

        import time
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = self.model.generate_content(
                    prompt,
                    generation_config={"response_mime_type": "application/json"}
                )
                if response.text:
                    gaps = json.loads(response.text)
                    logger.info(f"Gap Analysis Completed: Found {len(gaps.get('missing_topics', []))} missing topics.")
                    return gaps
            except Exception as e:
                err_str = str(e).lower()
                if "429" in err_str or "quota" in err_str or "resource_exhausted" in err_str:
                    logger.warning("API Quota Full. Skipping Gap Detection for this cycle.")
                    return {"missing_topics": []}
                elif attempt < max_retries - 1:
                    wait_time = (2 ** attempt) * 5
                    logger.warning(f"AI Error. Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Gap Detection Error: {e}")
                    break
            
        return {"missing_topics": []}
