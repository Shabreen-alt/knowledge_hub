import google.generativeai as genai
import json
import time
import sys
import io
import warnings
warnings.filterwarnings("ignore", category=FutureWarning)
from deep_translator import GoogleTranslator

# Force UTF-8 encoding for Windows Console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        # Fallback for older python
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

class ContentTransformer:
    def __init__(self, api_key=None):
        self.api_key = api_key
        self.translator = GoogleTranslator(source='auto', target='te')
        
        if api_key:
            try:
                genai.configure(api_key=api_key)
                self.model = genai.GenerativeModel('gemini-2.0-flash')
                self.use_ai = True
                print("AI Mode: Gemini Activated")
            except Exception as e:
                print(f"AI Config Error: {e}. Switching to Offline Mode.")
                self.use_ai = False
        else:
            print("AI Mode: Offline (Translator Only)")
            self.use_ai = False

    def nuclear_clean(self, text, is_post_ai=False):
        """Reverted: Now only performs basic branding and URL cleanup to avoid data loss."""
        if not text: return ""
        
        import re
        # Basic URL stripping
        text = re.sub(r'http[s]?://\S+', '', text).strip()
        
        # Simple Branding replacement
        text = text.replace("BabyCenter", "Sakhi Health").replace("babycenter", "Sakhi Health")
        
        return text

    def offline_transform(self, title, content):
        """Fallback: No Paraphrasing, Just Direct Translation + NUCLEAR CLEANING"""
        try:
            # CLEAN FIRST
            clean_content = self.nuclear_clean(content)
            if not clean_content: return None
            
            # Simple summary: First 300 chars
            summary_en = clean_content[:300] + "..." if len(clean_content) > 300 else clean_content

            # Translate Title and Summary
            title_te = self.translator.translate(title)
            summary_te = self.translator.translate(summary_en)
            
            content_en_safe = clean_content[:4500] 
            content_te = self.translator.translate(content_en_safe)

            return {
                "title_en": title,
                "summary_en": summary_en,
                "content_en": clean_content,
                "title_te": title_te,
                "summary_te": summary_te,
                "content_te": content_te
            }
        except Exception as e:
            print(f"Translator Error: {e}")
            return None

    def transform_content(self, title, content):
        if not content or len(content) < 50:
            return None

        # MANDATORY NUCLEAR CLEAN BEFORE AI
        clean_content = self.nuclear_clean(content)
        if not clean_content or len(clean_content) < 50:
            return None

        # 1. Try Gemini AI First
        if self.use_ai:
            prompt = f"""
            You are an expert editor for "Sakhi Health", a premium pregnancy health portal.
            
            Task 0: **STRICT BRANDING REMOVAL**
            - You MUST remove any mention of "BabyCenter", "ACOG", "Mayo Clinic", or other sources from the Title and Body.
            - Replace them with "Sakhi Health" or "our hospital" where appropriate.
            
            Task 1: **Complete Detailed Paraphrase**
            - **CRITICAL**: DO NOT SUMMARIZE. DO NOT SHORTEN. DO NOT OMIT ANYTHING.
            - **CRITICAL**: We need MASSIVE amount of data. If the input is 2000 words, your output MUST be 2000 words.
            - **CRITICAL**: Paraphrase every single tip, every single heading, every quote, and every explanation. 
            - **CRITICAL**: Keep the medical guidance 100% intact and detailed.
            - **STRUCTURE**: Use Markdown formatting. Use `###` or `####` for subheadings.
            - **CRITICAL**: Do NOT include metadata (Author, Date, Reviewer, Citations).
            - Tone: Supportive, professional, authoritative ("Sakhi" mentor persona).

            Task 2: **Create a Clean Summary**.
            - Write a 2-3 sentence overview. Do NOT use "This article...".
            
            Task 3: **Translate** to **Telugu**.
            - Translate only the core health content. Do NOT translate citations or junk.
            
            Task 4: **Classify with Reasoning**. 
            Match the content to the correct IDs. BE SPECIFIC.
            
            - **Life Stage ID**: 1: Fertility, 2: Pregnancy, 3: Postpartum, 4: Newborn Care, 5: Early Parenting.
            - **Perspective ID**: 1: Medical, 2: Emotional, 3: Nutritional, 4: Financial.

            **STRICT CONCEPT RULE**:
            - If the article is about **Baby Names**, **Product Reviews**, **Shopping**, **Non-Medical lists**, or **General Parenting Tips** that don't fit the 4 medical/health perspectives, you MUST return:
              - "title_en": "INVALID"
              - "life_stage_id": null
              - "perspective_id": null
            
            Original Article:
            Title: {title}
            Content: {clean_content}
            
            Return ONLY a valid JSON object:
            {{
                "title_en": "Branding-free Paraphrased Title",
                "summary_en": "English Summary",
                "content_en": "Detailed Paraphrased Content",
                "title_te": "Telugu Title",
                "summary_te": "Telugu Summary",
                "content_te": "Telugu Content",
                "life_stage_id": integer or null,
                "perspective_id": integer or null,
                "classification_reasoning": "Reasoning for picking these IDs"
            }}
            """
            try:
                # Implement Retry with Backoff (Fail Fast on Quota)
                max_retries = 3
                for attempt in range(max_retries):
                    try:
                        response = self.model.generate_content(
                            prompt, 
                            generation_config={"response_mime_type": "application/json"}
                        )
                        if response.text:
                            return json.loads(response.text)
                    except Exception as e:
                        err_str = str(e).lower()
                        if any(x in err_str for x in ["429", "quota", "resource_exhausted", "internal error", "service unavailable", "limit"]):
                            print(f"API Quota or Service Limit. Falling back to offline mode for this article.")
                            break # Fail fast to allow offline translation fall-through
                        elif attempt < max_retries - 1:
                            wait_time = (2 ** attempt) * 5 # 5s, 10s, 20s
                            print(f"AI Error. Retrying in {wait_time}s... (Attempt {attempt+1}/{max_retries})")
                            time.sleep(wait_time)
                        else:
                            raise e
            except Exception as e:
                print(f"Gemini Failed ({e}). Falling back to Offline Translation.")
        
        # 2. Fallback to Offline Mode
        print("performing offline translation (No Paraphrasing available)")
        return self.offline_transform(title, content)
