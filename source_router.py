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

class SourceRouter:
    def __init__(self, api_key):
        self.api_key = api_key
        try:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-2.0-flash')
            self.use_ai = True
            logger.info("Source Router: Gemini Activated")
        except Exception as e:
            logger.error(f"Source Router Config Error: {e}")
            self.use_ai = False

        self.sources = {
            "WHO": "https://www.who.int/news-room/fact-sheets",
            "NHS": "https://www.nhs.uk/conditions/pregnancy-and-baby/",
            "CDC": "https://www.cdc.gov/pregnancy/index.html",
            "Mayo Clinic": "https://www.mayoclinic.org/healthy-lifestyle/pregnancy-week-by-week",
            "UNICEF": "https://www.unicef.org/parenting/",
            "BabyCenter": "https://www.babycenter.com/pregnancy"
        }

    def route_topic(self, topic):
        """AI decides the best source for a given topic."""
        if not self.use_ai:
            return "BabyCenter", self.sources["BabyCenter"]

        prompt = f"""
        You are an intelligent knowledge router for a maternal health system.
        Given a topic, decide which trusted source is best suited for clinical accuracy or practical advice.

        Topic: {topic}

        Available Sources:
        - WHO (Global policy, clinical facts)
        - NHS (Practical health advice, clinical standards)
        - CDC (Disease prevention, health statistics)
        - Mayo Clinic (In-depth medical conditions, nutrition)
        - UNICEF (Parenting, global child health)
        - BabyCenter (General pregnancy week-by-week, lifestyle)

        Return ONLY a valid JSON object:
        {{
          "source_name": "WHO|NHS|CDC|Mayo Clinic|UNICEF|BabyCenter",
          "reasoning": "Brief explanation"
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
                    result = json.loads(response.text)
                    source_name = result.get('source_name', 'BabyCenter')
                    url = self.sources.get(source_name, self.sources["BabyCenter"])
                    logger.info(f"Routed topic '{topic}' to {source_name}")
                    return source_name, url
            except Exception as e:
                if "429" in str(e):
                    logger.warning(f"API Quota Full. Skipping Intelligent Routing.")
                    return "BabyCenter", self.sources["BabyCenter"]
                elif attempt < max_retries - 1:
                    wait_time = (2 ** attempt) * 5
                    logger.warning(f"AI Error. Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Routing Error: {e}")
                    break
            
        return "BabyCenter", self.sources["BabyCenter"]
