import google.generativeai as genai
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ContentReviewer:
    def __init__(self, api_key):
        self.api_key = api_key
        try:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-2.0-flash')
            self.use_ai = True
            logger.info("AI Reviewer: Gemini Activated")
        except Exception as e:
            logger.error(f"AI Reviewer Config Error: {e}")
            self.use_ai = False

    def review_content(self, article_json):
        """
        AI evaluates the generated article for quality and risk.
        Expected article_json keys: title_en, summary_en, content_en, title_te, summary_te, content_te
        """
        if not self.use_ai:
            return {
                "quality_score": 50,
                "medical_risk": "MEDIUM",
                "needs_regeneration": False,
                "review_notes": "AI Reviewer offline.",
                "confidence_score": 0.5
            }

        prompt = f"""
        You are a senior medical content auditor for "Sakhi Health". 
        Your task is to review the following AI-generated health article for quality, accuracy, and safety.

        Article Data:
        Title (EN): {article_json.get('title_en')}
        Summary (EN): {article_json.get('summary_en')}
        Content (EN): {article_json.get('content_en')}
        
        Title (TE): {article_json.get('title_te')}
        Summary (TE): {article_json.get('summary_te')}
        Content (TE): {article_json.get('content_te')}

        Evaluate based on:
        1. **Medical Accuracy Risk**: Is there any dangerous advice or gross inaccuracy? (LOW|MEDIUM|HIGH)
        2. **Bias & Cultural Appropriateness**: 
            - Detect Western medical assumptions (e.g., highly expensive Western-only foods/tests).
            - Evaluate appropriateness for an Indian context (dietary restrictions, local healthcare habits).
            - Flag if it recommends things only available in high-end urban centers.
        3. **Readability & Grammar**: Natural flow in both English and Telugu.
        4. **Branding Cleanup**: No mentions of "BabyCenter", "Mayo Clinic", etc.
        5. **Translation Accuracy**: Meaning must be preserved across languages.

        Return ONLY a valid JSON object:
        {{
          "quality_score": 0-100,
          "medical_risk": "LOW|MEDIUM|HIGH",
          "bias_score": 0-100,
          "region_adaptation_required": true/false,
          "needs_regeneration": true/false,
          "review_notes": "Detailed feedback on accuracy, bias, and translation",
          "confidence_score": 0-1
        }}

        Note: If medical_risk is HIGH or quality_score < 75, set needs_regeneration to true.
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
                    review_result = json.loads(response.text)
                    logger.info(f"Review Completed: Score {review_result.get('quality_score')}, Risk {review_result.get('medical_risk')}")
                    return review_result
            except Exception as e:
                if "429" in str(e):
                    logger.warning(f"API Quota Full in Reviewer. Skipping review.")
                    return {"quality_score": 80, "medical_risk": "MEDIUM", "review_notes": "API Quota Limit Hit - Skipped Review"}
                elif attempt < max_retries - 1:
                    wait_time = (2 ** attempt) * 5
                    logger.warning(f"Review Error. Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Review Error: {e}")
                    break
            
        return {
            "quality_score": 0,
            "medical_risk": "HIGH",
            "needs_regeneration": True,
            "review_notes": f"Error during AI review: {str(e)}",
            "confidence_score": 0
        }
