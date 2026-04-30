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

class APIKeyManager:
    def __init__(self, keys):
        if isinstance(keys, str):
            self.keys = [k.strip() for k in keys.split(',') if k.strip()]
        else:
            self.keys = keys if keys else []
        self.current_index = 0

    def get_current_key(self):
        if not self.keys: return None
        return self.keys[self.current_index]

    def rotate(self):
        if not self.keys or len(self.keys) <= 1:
            return False
        self.current_index = (self.current_index + 1) % len(self.keys)
        print(f"🔄 Rotating to next API key (Key #{self.current_index + 1})")
        return True

    def has_keys(self):
        return len(self.keys) > 0

class ContentTransformer:
    def __init__(self, api_keys=None):
        self.key_manager = APIKeyManager(api_keys)
        self.translator = GoogleTranslator(source='auto', target='te')
        self.configure_genai()

    def configure_genai(self):
        current_key = self.key_manager.get_current_key()
        if current_key:
            try:
                genai.configure(api_key=current_key)
                self.model_name = 'gemini-2.0-flash'
                self.model = genai.GenerativeModel(self.model_name)
                self.use_ai = True
                print(f"AI Mode: {self.model_name} Activated (Key #{self.key_manager.current_index + 1})")
            except Exception as e:
                print(f"AI Config Error: {e}. Switching to Offline Mode.")
                self.use_ai = False
        else:
            print("AI Mode: Offline (No API Keys provided)")
            self.use_ai = False

    def nuclear_clean(self, text, is_post_ai=False):
        """Removes source branding, metadata junk, and cleans up text."""
        if not text: return ""
        import re
        
        # 1. Remove URLs
        text = re.sub(r'http[s]?://\S+', '', text).strip()
        
        # 2. Branding removal
        sources = ["BabyCenter", "ACOG", "Mayo Clinic", "WHO", "UNICEF", "NHS", "WebMD"]
        for source in sources:
            text = text.replace(source, "Sakhi Health").replace(source.lower(), "Sakhi Health")
            
        # 3. Metadata Junk Patterns (Nuclear Clean)
        junk_patterns = [
            r'Medically reviewed by.*', r'Written by.*', r'Published on.*', 
            r'lb', r'kg', r'ft', r'in', r'cm', r'weight', r'height',
            r'See image below.*', r'Photo credit:.*', r'Image credit:.*', 
            r'Photo by.*', r'Credit:.*', r'Courtesy of.*',
            r'\[.*?\]', r'\(.*?(image|photo|video).*?\)', r'\|',
            r'Accessed on.*', r'Editorial Team', r'Sakhi Health Team'
        ]
        for pattern in junk_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
            
        return text.strip()

    def offline_transform(self, title, content):
        """Fallback: No Paraphrasing, Just Direct Translation + BRANDING REMOVAL"""
        try:
            # CLEAN FIRST
            clean_content = self.nuclear_clean(content)
            if not clean_content: return None
            
            # Simple summary for the card: First 300 chars
            summary_en = clean_content[:300] + "..." if len(clean_content) > 300 else clean_content

            # Translate Title and Summary
            title_te = self.translator.translate(title)
            summary_te = self.translator.translate(summary_en)
            
            content_te = self.translator.translate(clean_content)

            return {
                "title_en": self.nuclear_clean(title),
                "summary_en": self.nuclear_clean(summary_en),
                "content_en": clean_content,
                "title_te": title_te,
                "summary_te": summary_te,
                "content_te": content_te,
                "life_stage_id": 1, # Default fallbacks
                "perspective_id": 1,
                "author_name": "Sakhi Medical Board",
                "read_time_minutes": 5
            }
        except Exception as e:
            print(f"Translator Error: {e}")
            return None

    def transform_content(self, title, content):
        if not content or len(content) < 50:
            return None

        clean_content = self.nuclear_clean(content)
        if not clean_content or len(clean_content) < 50:
            return None

        if self.use_ai:
            prompt = f"""
            You are the Senior Medical Editor for "Sakhi Health", a premium bilingual pregnancy portal.
            
            ### CORE MISSION:
            1. **Meaning Preservation**: Do NOT lose any medical meaning, symptoms, or advice. Be thorough.
            2. **Branding Neutrality**: Replace ALL external sources with "Sakhi Health" or "our specialists".
            3. **Bilingual Excellence**: Provide both high-quality English and Colloquial Telugu.
            4. **STRICT RELEVANCE**: Only process content related to Pregnancy, Fertility, Maternal Health, or Baby Care. 
            5. **MEDIA STRIPPING**: ABSOLUTELY REMOVE any mention of images, photos, videos, or galleries (e.g., "See image below", "Photo credit: XYZ", "Click here for video").
            
            ### TASK 1: Full Article Transformation (English)
            - Format the content using **Markdown** (## for headers, ** for bold keywords, - for bullets).
            - Use a numbered section approach (e.g., ## 1. Introduction, ## 2. Causes).
            - Paraphrase the full article into a professional but simple 6th-grade reading level.
            - **MANDATORY**: End the English content with a "⚠️ **IMPORTANT NOTE:**" advising the user to consult a doctor.
            
            ### TASK 2: Full Article Transformation (Colloquial Telugu)
            - Provide a **FULL translation** of the simplified English article.
            - **BILINGUAL NUANCE**: For technical medical words, keep the English term in parentheses after the Telugu word.
                * Example: "గర్భాశయానికి (Uterus)", "బ్లీడింగ్ (Bleeding)", "మిస్క్యారేజ్ (Miscarriage)".
            - Use **Colloquial Telugu** (spoken-style, e.g., using words like 'కామన్', 'నార్మలే', 'డేంజర్').
            - Maintain the exact same Markdown structure (headers/bullets) as the English version.
            - **MANDATORY**: End the Telugu content with a "⚠️ **ముఖ్య గమనిక (IMPORTANT NOTE):**" advising the user to consult a doctor.
            
            ### TASK 4: Mandatory Media Summarization
            - If the original text contains "[Media Description: ...]" or "[Video/Image Context: ...]", you MUST summarize it.
            - **Integration**: Do not just list it. Incorporate it into the FLOW of the article content (e.g., "In a helpful video accompanying this guide, experts explain that...").
            - **Goal**: Since we cannot show the video/image in the UI, your text must "be the video" for the reader by explaining its key visual advice.
            
            ### TASK 3: Structured Metadata
            - **Life Stage ID**: 1:Fertility, 2:Pregnancy, 3:Postpartum, 4:Newborn Care, 5:Early Parenting.
            - **Perspective ID**: 1:Medical, 2:Emotional, 3:Nutritional, 4:Financial.
            - **Author**: Suggest a generic author name (e.g., "Sakhi Medical Board").
            - **Read Time**: Estimate read time in minutes.
            
            **STRICT REJECTION**:
            If content is NOT medical/health related (Shopping, Products, Names), return "title_en": "INVALID".

            ### PREMIUM NEATNESS STANDARDS:
            1. **Spacing**: Use double newlines (`\n\n`) between ALL headers, paragraphs, and list items for perfect readability on the live website.
            2. **Impact Summaries**: Summaries must be exactly 2-3 sentences. They must be impactful and hook the reader immediately.
            3. **Markdown Mastery**: Use `##` for section headers and `**` for highlighting key medical terms. Never use `#` (H1).
            4. **Cleanliness**: Absolutely no technical symbols, no "Karen Miles" names, and no measurement noise (lb/kg/ft).
            5. **Bilingual Flow**: The English content must be followed by the Telugu content, each with identical, neat structure.

            Original Article:
            Title: {title}
            Content: {clean_content}
            
            Return ONLY a valid JSON object:
            {{
                "title_en": "Medical-Grade English Title",
                "summary_en": "2-3 sentence English summary",
                "content_en": "Detailed Paraphrased English Content (Markdown)",
                "title_te": "Colloquial Telugu Title",
                "summary_te": "Colloquial Telugu Summary",
                "content_te": "Colloquial Telugu Content (Markdown)",
                "life_stage_id": integer,
                "perspective_id": integer,
                "author_name": "Author Name",
                "read_time_minutes": integer,
                "classification_reasoning": "Brief explanation"
            }}
            """
            try:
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
                        if "429" in str(e).lower():
                            if self.key_manager.rotate():
                                self.configure_genai()
                                time.sleep(2)
                                continue # Retry with new key
                            
                            # If no more keys to rotate, try model fallback
                            if self.model_name == "gemini-2.0-flash":
                                print("Gemini 2.0 Quota hit and no more keys. Trying Gemini 1.5 Flash fallback...")
                                self.model_name = "gemini-1.5-flash-latest"
                                self.model = genai.GenerativeModel(self.model_name)
                                time.sleep(10) 
                                continue 
                            else:
                                print(f"Quota Limit on {self.model_name}. Falling back to offline.")
                                break
                        elif attempt < max_retries - 1:
                            time.sleep((2 ** attempt) * 5)
                        else: raise e
            except Exception as e:
                print(f"Gemini Full Error: {e}")
                return self.offline_transform(title, content)
        
        return self.offline_transform(title, content)
        
        # 2. Fallback to Offline Mode
        print("performing offline translation (No Paraphrasing available)")
        return self.offline_transform(title, content)

    def extract_metadata(self, text):
        """Extracts structured metadata from raw text for the ingestion dashboard."""
        if not self.use_ai:
            return {"slug": "article", "life_stage": "2 - Pregnancy", "perspective": "1 - Medical", "author": "Editorial Team", "read_time": 5}
            
        prompt = f"""
        Analyze the following medical text and provide structured metadata for ingestion.
        
        Text: {text[:4000]}
        
        Provide the result in JSON format ONLY:
        {{
            "slug": "url-friendly-slug",
            "life_stage": "One of: 1-Pre-conception, 2-Pregnancy, 3-Postpartum, 4-Infant Care, 5-General Health",
            "perspective": "One of: 1-Medical, 2-Lifestyle, 3-Nutritional, 4-Emotional",
            "author": "Suggested author name (e.g., Editorial Team)",
            "read_time": estimated minutes to read (number)
        }}
        """
        try:
            response = self.model.generate_content(prompt)
            import re
            match = re.search(r'\{.*\}', response.text, re.DOTALL)
            if match:
                return json.loads(match.group())
            return json.loads(response.text)
        except Exception as e:
            print(f"Metadata Extraction Error: {e}")
            return {"slug": "article", "life_stage": "2 - Pregnancy", "perspective": "1 - Medical", "author": "Editorial Team", "read_time": 5}
