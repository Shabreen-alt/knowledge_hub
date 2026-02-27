-- Phase 1: Add AI Quality Review Columns
ALTER TABLE public.sakhi_knowledge_hub 
ADD COLUMN IF NOT EXISTS quality_score INTEGER,
ADD COLUMN IF NOT EXISTS medical_risk TEXT,
ADD COLUMN IF NOT EXISTS requires_manual_review BOOLEAN DEFAULT FALSE,
ADD COLUMN IF NOT EXISTS review_notes TEXT,
ADD COLUMN IF NOT EXISTS confidence_score FLOAT;
