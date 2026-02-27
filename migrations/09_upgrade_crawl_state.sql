-- Migration: Upgrade crawl_state for resilience and tracking
-- Date: 2026-02-27

ALTER TABLE public.crawl_state
ADD COLUMN IF NOT EXISTS last_processed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
ADD COLUMN IF NOT EXISTS processing_status TEXT DEFAULT 'pending',
ADD COLUMN IF NOT EXISTS failure_count INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS http_status_code INTEGER;

-- Ensure processing_status is initialized for existing rows
UPDATE public.crawl_state
SET processing_status = 'processed'
WHERE processing_status IS NULL AND last_crawled_at IS NOT NULL;
