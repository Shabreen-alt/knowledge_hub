-- ==========================================
-- SAKHI KNOWLEDGE HUB CORE FOUR SCHEMA
-- ==========================================

create table if not exists public.sakhi_life_stages (
  id serial not null,
  name text not null,
  description text null,
  sort_order integer null default 0,
  constraint sakhi_life_stages_pkey primary key (id)
) TABLESPACE pg_default;

create table if not exists public.sakhi_perspectives (
  id serial not null,
  name text not null,
  description text null,
  sort_order integer null default 0,
  constraint sakhi_perspectives_pkey primary key (id)
) TABLESPACE pg_default;

create table if not exists public.sakhi_knowledge_hub (
  id serial not null,
  slug text not null,
  title text not null,
  summary text null,
  content text not null,
  title_te text null,
  summary_te text null,
  content_te text null,
  life_stage_id integer null,
  perspective_id integer null,
  author_name text null,
  read_time_minutes integer null default 5,
  is_featured boolean null default false,
  published_at timestamp without time zone null default now(),
  updated_at timestamp without time zone null,
  url text unique,
  constraint sakhi_knowledge_hub_pkey primary key (id),
  constraint sakhi_knowledge_hub_slug_key unique (slug),
  constraint sakhi_knowledge_hub_life_stage_id_fkey foreign KEY (life_stage_id) references sakhi_life_stages (id),
  constraint sakhi_knowledge_hub_perspective_id_fkey foreign KEY (perspective_id) references sakhi_perspectives (id)
) TABLESPACE pg_default;

create table if not exists public.crawl_state (
  url text primary key,
  content_hash text,
  last_crawled_at timestamp with time zone default now(),
  status text default 'processed'
) TABLESPACE pg_default;

