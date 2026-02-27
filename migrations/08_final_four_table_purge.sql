-- Migration 08: Final Four-Table Purge (System Streamlining)
-- This script retains only the "Core Four" tables and purges everything else.

-- 1. DROP Unnecessary Audit/Automation Tables
DROP TABLE IF EXISTS public.article_sources CASCADE;
DROP TABLE IF EXISTS public.article_versions CASCADE;
DROP TABLE IF EXISTS public.system_health CASCADE;
DROP TABLE IF EXISTS public.feedback_intelligence CASCADE;
DROP TABLE IF EXISTS public.scraped_articles CASCADE;
DROP TABLE IF EXISTS public.knowledge_graph_entities CASCADE;
DROP TABLE IF EXISTS public.knowledge_graph_relations CASCADE;

-- 2. Clean Up sakhi_knowledge_hub
-- We keep the Core requested columns + URL (for crawl_state memory)
-- We remove all advanced AI scores and metrics

ALTER TABLE public.sakhi_knowledge_hub 
DROP COLUMN IF EXISTS quality_score,
DROP COLUMN IF EXISTS medical_risk,
DROP COLUMN IF EXISTS source_trust_score,
DROP COLUMN IF EXISTS evidence_level,
DROP COLUMN IF EXISTS citation_count,
DROP COLUMN IF EXISTS primary_source_domain,
DROP COLUMN IF EXISTS bias_score,
DROP COLUMN IF EXISTS region_adaptation_required,
DROP COLUMN IF EXISTS publish_status,
DROP COLUMN IF EXISTS auto_publish,
DROP COLUMN IF EXISTS embedding,
DROP COLUMN IF EXISTS confidence_score,
DROP COLUMN IF EXISTS review_notes;

-- 3. Ensure Core Four Integrity
-- Life Stages (Already exists)
-- Perspectives (Already exists)
-- Crawl State (Retained as "Robot Memory")
CREATE TABLE IF NOT EXISTS public.crawl_state (
    url TEXT PRIMARY KEY,
    content_hash TEXT,
    last_crawled_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    status TEXT DEFAULT 'processed'
);

-- 4. Final Constraints Check for sakhi_knowledge_hub
ALTER TABLE public.sakhi_knowledge_hub 
ALTER COLUMN slug SET NOT NULL,
ALTER COLUMN title SET NOT NULL,
ALTER COLUMN content SET NOT NULL;

-- Ensure Foreign Keys (requested)
DO $$ 
BEGIN 
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'sakhi_knowledge_hub_life_stage_id_fkey') THEN
        ALTER TABLE public.sakhi_knowledge_hub 
        ADD CONSTRAINT sakhi_knowledge_hub_life_stage_id_fkey 
        FOREIGN KEY (life_stage_id) REFERENCES sakhi_life_stages (id);
    END IF;
    
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'sakhi_knowledge_hub_perspective_id_fkey') THEN
        ALTER TABLE public.sakhi_knowledge_hub 
        ADD CONSTRAINT sakhi_knowledge_hub_perspective_id_fkey 
        FOREIGN KEY (perspective_id) REFERENCES sakhi_perspectives (id);
    END IF;
END $$;
