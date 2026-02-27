-- Migration 07: Hybrid Schema Alignment
-- Aligns with user-requested columns while preserving Level-6 Automation metadata.

-- 1. Ensure Dependencies Exist
CREATE TABLE IF NOT EXISTS public.sakhi_perspectives (
  id serial not null,
  name text not null,
  description text null,
  sort_order integer null default 0,
  constraint sakhi_perspectives_pkey primary key (id)
);

CREATE TABLE IF NOT EXISTS public.sakhi_life_stages (
  id serial not null,
  name text not null,
  description text null,
  sort_order integer null default 0,
  constraint sakhi_life_stages_pkey primary key (id)
);

-- 2. Align sakhi_knowledge_hub
ALTER TABLE public.sakhi_knowledge_hub 
-- Add requested columns or ensures they have correct defaults
ADD COLUMN IF NOT EXISTS author_name TEXT,
ADD COLUMN IF NOT EXISTS read_time_minutes INTEGER DEFAULT 5,
ADD COLUMN IF NOT EXISTS is_featured BOOLEAN DEFAULT FALSE,
ADD COLUMN IF NOT EXISTS published_at TIMESTAMP WITHOUT TIME ZONE DEFAULT NOW(),
ADD COLUMN IF NOT EXISTS title_te TEXT,
ADD COLUMN IF NOT EXISTS summary_te TEXT,
ADD COLUMN IF NOT EXISTS content_te TEXT;

-- 3. Ensure Foreign Keys and Constraints
-- Slug uniqueness (requested)
DO $$ 
BEGIN 
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'sakhi_knowledge_hub_slug_key') THEN
        ALTER TABLE public.sakhi_knowledge_hub ADD CONSTRAINT sakhi_knowledge_hub_slug_key UNIQUE (slug);
    END IF;
END $$;

-- Life Stage FK
DO $$ 
BEGIN 
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'sakhi_knowledge_hub_life_stage_id_fkey') THEN
        ALTER TABLE public.sakhi_knowledge_hub 
        ADD CONSTRAINT sakhi_knowledge_hub_life_stage_id_fkey 
        FOREIGN KEY (life_stage_id) REFERENCES sakhi_life_stages (id);
    END IF;
END $$;

-- Perspective FK
DO $$ 
BEGIN 
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'sakhi_knowledge_hub_perspective_id_fkey') THEN
        ALTER TABLE public.sakhi_knowledge_hub 
        ADD CONSTRAINT sakhi_knowledge_hub_perspective_id_fkey 
        FOREIGN KEY (perspective_id) REFERENCES sakhi_perspectives (id);
    END IF;
END $$;

-- 4. Preserve Automation Metadata (In case of fresh install or cleanup)
ALTER TABLE public.sakhi_knowledge_hub 
ADD COLUMN IF NOT EXISTS url TEXT UNIQUE,
ADD COLUMN IF NOT EXISTS quality_score INTEGER,
ADD COLUMN IF NOT EXISTS medical_risk TEXT,
ADD COLUMN IF NOT EXISTS source_trust_score INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS publish_status TEXT DEFAULT 'REVIEW_REQUIRED',
ADD COLUMN IF NOT EXISTS auto_publish BOOLEAN DEFAULT FALSE,
ADD COLUMN IF NOT EXISTS confidence_score INTEGER,
ADD COLUMN IF NOT EXISTS review_notes TEXT;

-- Note: Embeddings (pgvector) are handled in migration 02.
