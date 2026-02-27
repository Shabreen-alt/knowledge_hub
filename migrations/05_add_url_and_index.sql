-- Migration 05: Add missing URL column and refresh schema cache
ALTER TABLE sakhi_knowledge_hub ADD COLUMN IF NOT EXISTS url TEXT;

-- Index for URL lookups in crawl_state
CREATE INDEX IF NOT EXISTS idx_crawl_state_url ON crawl_state(url);
