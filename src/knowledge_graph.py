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

class KnowledgeGraphBuilder:
    def __init__(self, api_key, supabase_client):
        self.api_key = api_key
        self.supabase = supabase_client
        try:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-2.0-flash')
            self.use_ai = True
            logger.info("Knowledge Graph: Gemini Activated")
        except Exception as e:
            logger.error(f"Knowledge Graph Config Error: {e}")
            self.use_ai = False

    def offline_extract(self, article_id, text):
        """Rule-based extraction for common maternal health keywords when AI is offline."""
        logger.info(f"Performing offline keyword extraction for article {article_id}")
        keywords = {
            "Folic Acid": ["PREVENTS", "Birth Defects"],
            "Iron": ["SYMPTOM_OF", "Anemia"],
            "Nausea": ["SYMPTOM_OF", "Morning Sickness"],
            "Vomiting": ["SYMPTOM_OF", "Morning Sickness"],
            "Fatigue": ["SYMPTOM_OF", "Pregnancy"],
            "Calcium": ["SUPPORTS", "Bone Development"],
            "Walking": ["BENEFITS", "Labor Preparation"],
            "Protein": ["SUPPORTS", "Fetal Growth"],
            "Symptoms": ["RELATED_TO", "Pregnancy Conditions"],
            "Pregnancy": ["INVOLVES", "Fetal Development"],
            "Baby": ["REQUIRES", "Care and Nutrition"],
            "Health": ["ESSENTIAL_FOR", "Smooth Pregnancy"],
            "Doctor": ["PROVIDES", "Medical Guidance"],
            "Trimester": ["PART_OF", "Pregnancy Journey"],
            "Labor": ["END_OF", "Pregnancy"],
            "Cramps": ["SYMPTOM_OF", "Pregnancy Body Changes"],
            "Sleep": ["IMPORTANT_FOR", "Maternal Health"]
        }
        
        found = []
        text_lower = text.lower()
        for key, val in keywords.items():
            if key.lower() in text_lower:
                rel = {
                    "entity_1": key,
                    "relationship": val[0],
                    "entity_2": val[1],
                    "confidence": 0.8
                }
                found.append(rel)
                
                # Store in DB
                try:
                    self.supabase.table('sakhi_knowledge_graph').insert({
                        'entity_1': rel['entity_1'],
                        'relationship': rel['relationship'],
                        'entity_2': rel['entity_2'],
                        'confidence_score': rel['confidence'],
                        'source_article_id': article_id
                    }).execute()
                except Exception as e:
                    logger.error(f"Graph DB Error: {e}")
        
        if not found:
            logger.warning(f"No keywords matched for Knowledge Graph in article {article_id}")
                    
        return found

    def extract_entities_and_relations(self, article_id, text):
        """Extract structured medical entities and their relationships."""
        if not self.use_ai:
            return self.offline_extract(article_id, text)

        prompt = f"""
        You are a medical knowledge graph engineer.
        Extract entities and relationships from the following text.
        Focus on: Symptoms, Conditions, Treatments, Nutrients, Risks, Life stages.

        Text: {text[:4000]}

        Return ONLY a valid JSON list of objects:
        [
          {{
            "entity_1": "Nausea",
            "relationship": "SYMPTOM_OF",
            "entity_2": "Morning Sickness",
            "confidence": 0.95
          }}
        ]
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
                    relations = json.loads(response.text)
                    logger.info(f"Extracted {len(relations)} relationships for article {article_id}")
                    
                    # Store in DB
                    for rel in relations:
                        db_row = {
                            'entity_1': rel['entity_1'],
                            'relationship': rel['relationship'],
                            'entity_2': rel['entity_2'],
                            'confidence_score': rel.get('confidence', 1.0),
                            'source_article_id': article_id
                        }
                        self.supabase.table('sakhi_knowledge_graph').insert(db_row).execute()
                    
                    return relations
            except Exception as e:
                if "429" in str(e) or "quota" in str(e).lower() or "limit" in str(e).lower():
                    logger.warning(f"API Quota Full in Knowledge Graph. Falling back to offline extraction.")
                    return self.offline_extract(article_id, text)
                elif attempt < max_retries - 1:
                    wait_time = (2 ** attempt) * 5
                    logger.warning(f"Graph Error. Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Graph Extraction Error: {e}")
                    break
            
        return self.offline_extract(article_id, text)
