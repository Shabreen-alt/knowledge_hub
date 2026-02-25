import google.generativeai as genai
import json
import time
from deep_translator import GoogleTranslator

class ContentTransformer:
    def __init__(self, api_key=None):
        self.api_key = api_key
        self.translator = GoogleTranslator(source='auto', target='te')
        
        if api_key:
            try:
                genai.configure(api_key=api_key)
                self.model = genai.GenerativeModel('gemini-pro')
                self.use_ai = True
                print("✨ AI Mode: Gemini Activated")
            except Exception as e:
                print(f"⚠️ AI Config Error: {e}. Switching to Offline Mode.")
                self.use_ai = False
        else:
            print("🌐 AI Mode: Offline (Translator Only)")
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
            print(f"❌ Translator Error: {e}")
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
            Match the content to the correct IDs in our database. BE SPECIFIC.
            - **Life Stage ID** (integer):
                1: Fertility (Trying to conceive, ovulation, fertility tracking)
                2: Pregnancy (Symptoms, fetal development, trimesters, labor)
                3: Postpartum (Care after delivery, recovery, pelvic floor)
                4: Newborn Care (Infant care 0-12 months, breastfeeding)
                5: Early Parenting (Toddlers, behavior, schools)
            - **Perspective ID** (integer):
                IMPORTANT: Do NOT default to Medical (1) if it's about feelings or food.
                1: Medical (Check for specific clinical topics: anatomy, diseases, symptoms, treatments)
                2: Emotional (Check for feelings, relationships, sex, mood, stress, mental health)
                3: Nutritional (Check for diet, food safety, vitamins, eating for two, recipes)
                4: Financial (Check for costs, insurance, product prices, savings)
            
            Original Article:
            Title: {title}
            Content: {clean_content}
            
            Return ONLY a valid JSON object:
            {{
                "title_en": "Branding-free Paraphrased Title (Authorised by Doctors style)",
                "summary_en": "English Summary",
                "content_en": "Detailed Paraphrased Content",
                "title_te": "Telugu Title",
                "summary_te": "Telugu Summary",
                "content_te": "Telugu Content",
                "life_stage_id": integer,
                "perspective_id": integer,
                "classification_reasoning": "Reasoning for picking these IDs"
            }}
            """
            try:
                # Safety setting to reduce chance of blocking valid health content
                safety_settings = [
                    {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_ONLY_HIGH"},
                    {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_ONLY_HIGH"},
                    {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_ONLY_HIGH"},
                    {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_ONLY_HIGH"}
                ]
                response = self.model.generate_content(prompt, generation_config={"response_mime_type": "application/json"}, safety_settings=safety_settings)
                if response.text:
                    return json.loads(response.text)
            except Exception as e:
                print(f"⚠️ Gemini Failed ({e}). Falling back to Offline Translation.")
        
        # 2. Fallback to Offline Mode
        print("⚠️ performing offline translation (No Paraphrasing available)")
        return self.offline_transform(title, content)
