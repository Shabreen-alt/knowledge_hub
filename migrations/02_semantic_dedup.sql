-- Phase 2: Enable pgvector and add embedding column
CREATE EXTENSION IF NOT EXISTS vector;

ALTER TABLE public.sakhi_knowledge_hub 
ADD COLUMN IF NOT EXISTS embedding vector(768);

-- RPC Function for Similarity Search
CREATE OR REPLACE FUNCTION match_articles (
  query_embedding vector(768),
  match_threshold float,
  match_count int
)
RETURNS TABLE (
  id bigint,
  slug text,
  title text,
  similarity float
)
LANGUAGE plpgsql
AS $$
BEGIN
  RETURN QUERY
  SELECT
    skh.id,
    skh.slug,
    skh.title,
    1 - (skh.embedding <=> query_embedding) AS similarity
  FROM sakhi_knowledge_hub skh
  WHERE 1 - (skh.embedding <=> query_embedding) > match_threshold
  ORDER BY skh.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;
