-- Script to remove the 'url' column from the 'sakhi_knowledge_hub' table
-- RUN THIS IN SUPABASE SQL EDITOR

ALTER TABLE sakhi_knowledge_hub 
DROP COLUMN IF EXISTS url;

-- Verify the change
-- SELECT * FROM sakhi_knowledge_hub LIMIT 1;
