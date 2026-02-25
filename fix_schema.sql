-- RUN THIS IN SUPABASE SQL EDITOR TO FIX THE SCHEMA

ALTER TABLE sakhi_knowledge_hub 
ADD COLUMN IF NOT EXISTS url text UNIQUE;

ALTER TABLE sakhi_knowledge_hub 
ADD COLUMN IF NOT EXISTS title_te text;

ALTER TABLE sakhi_knowledge_hub 
ADD COLUMN IF NOT EXISTS summary_te text;

ALTER TABLE sakhi_knowledge_hub 
ADD COLUMN IF NOT EXISTS content_te text;

ALTER TABLE sakhi_knowledge_hub 
ADD COLUMN IF NOT EXISTS slug text;

-- Add constraint if not exists (Syntax for Postgres to check constraint is complex, so we just add column above)
-- To ensure slug is unique:
ALTER TABLE sakhi_knowledge_hub ADD CONSTRAINT sakhi_knowledge_hub_slug_key UNIQUE (slug);

-- Verify it worked by uncommenting below:
-- SELECT * FROM sakhi_knowledge_hub LIMIT 1;
