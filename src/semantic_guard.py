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
import logging
import numpy as np

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SemanticDeduplicator:
    def __init__(self, api_key, supabase_client):
        self.api_key = api_key
        self.supabase = supabase_client
        try:
            genai.configure(api_key=api_key)
            self.model = "models/gemini-embedding-001"
            self.use_ai = True
            logger.info("Semantic Guard: Gemini Embeddings Activated")
        except Exception as e:
            logger.error(f"Semantic Guard Config Error: {e}")
            self.use_ai = False

    def generate_embedding(self, text):
        """Generates a 768-dimensional embedding for the given text."""
        if not self.use_ai or not text:
            return None
        
        import time
        max_retries = 3
        for attempt in range(max_retries):
            try:
                # text-embedding-004 produces 768 dimensions by default
                result = genai.embed_content(
                    model=self.model,
                    content=text,
                    task_type="retrieval_document"
                )
                return result['embedding']
            except Exception as e:
                if "429" in str(e) or "quota" in str(e).lower() or "limit" in str(e).lower():
                    logger.warning(f"API Quota Full in Embedder. Skipping semantic check.")
                    return None
                elif attempt < max_retries - 1:
                    wait_time = (2 ** attempt) * 5
                    logger.warning(f"Embedding Error. Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Embedding Error: {e}")
                    break
        return None

    def is_duplicate(self, text, threshold=0.90):
        """
        Compares the embedding of the input text against existing embeddings in the DB.
        Returns (is_duplicate, similarity_score)
        """
        embedding = self.generate_embedding(text)
        if embedding is None:
            return False, 0.0

        try:
            # Supabase/Postgres RPC for vector similarity
            # Requires a function 'match_articles' to be defined in Supabase
            rpc_params = {
                'query_embedding': embedding,
                'match_threshold': threshold,
                'match_count': 1
            }
            
            response = self.supabase.rpc('match_articles', rpc_params).execute()
            
            if response.data and len(response.data) > 0:
                match = response.data[0]
                similarity = match.get('similarity', 0)
                logger.info(f"Similarity Search Result: Similarity {similarity:.4f}")
                return True, similarity
            
        except Exception as e:
            logger.error(f"Similarity Search Error: {e}")
            # Fallback: If RPC fails, we might not have pgvector or the function yet
            pass

        return False, 0.0
