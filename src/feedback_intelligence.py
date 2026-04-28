import logging

# Configure logging
logger = logging.getLogger("FeedbackIntelligence")

class FeedbackIntelligence:
    def __init__(self, supabase_client):
        self.supabase = supabase_client

    def log_interaction(self, query_text=None, article_id=None, engagement_type="click"):
        """Logs a user interaction to the intelligence table."""
        try:
            impact_score = 1
            if engagement_type == "dislike":
                impact_score = -5
            elif engagement_type == "query":
                impact_score = 3
            elif engagement_type == "click":
                impact_score = 2
                
            db_row = {
                "query_text": query_text,
                "article_id": article_id,
                "engagement_type": engagement_type,
                "impact_score": impact_score
            }
            self.supabase.table('feedback_intelligence').insert(db_row).execute()
        except Exception as e:
            logger.error(f"❌ Error logging feedback: {e}")

    def get_priority_topics(self):
        """
        Analyzes queries that didn't lead to a high-quality article 
        and returns them as priorities for the gap detector.
        """
        try:
            # Simple heuristic: find queries with no article_id associated 
            # or queries linked to low-quality articles.
            res = self.supabase.table('feedback_intelligence').select('query_text').is_('article_id', 'null').limit(50).execute()
            
            if not res.data:
                return []
                
            # Count occurrences to find frequent gaps
            topics = [item['query_text'] for item in res.data if item['query_text']]
            from collections import Counter
            counts = Counter(topics)
            
            # Return top 10 most requested but missing topics
            return [topic for topic, count in counts.most_common(10)]
            
        except Exception as e:
            logger.error(f"❌ Error fetching priority topics: {e}")
            return []

if __name__ == "__main__":
    # Test logic
    pass
