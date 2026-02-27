import logging

# Configure logging
logger = logging.getLogger("VersionManager")

class VersionManager:
    def __init__(self, supabase_client):
        self.supabase = supabase_client

    def archive_current_version(self, article_id, change_summary):
        """
        Moves the current state of an article into the article_versions table 
        before it gets updated.
        """
        try:
            # 1. Fetch current article data
            res = self.supabase.table('sakhi_knowledge_hub').select('*').eq('id', article_id).execute()
            if not res.data:
                return
            
            current = res.data[0]
            
            # 2. Determine next version number
            v_res = self.supabase.table('article_versions').select('version_number').eq('article_id', article_id).order('version_number', desc=True).limit(1).execute()
            next_v = 1
            if v_res.data:
                next_v = v_res.data[0]['version_number'] + 1
            
            # 3. Insert into versions table
            v_row = {
                "article_id": article_id,
                "version_number": next_v,
                "title_en": current.get('title'),
                "summary_en": current.get('summary'),
                "content_en": current.get('content'),
                "title_te": current.get('title_te'),
                "summary_te": current.get('summary_te'),
                "content_te": current.get('content_te'),
                "change_summary": change_summary
            }
            
            self.supabase.table('article_versions').insert(v_row).execute()
            logger.info(f"📜 Archived Version {next_v} for article {article_id}")
            
        except Exception as e:
            logger.error(f"❌ Versioning Error for article {article_id}: {e}")

if __name__ == "__main__":
    # Test logic
    pass
