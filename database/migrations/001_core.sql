BEGIN;
CREATE SCHEMA IF NOT EXISTS ai_media_factory;
CREATE TABLE IF NOT EXISTS ai_media_factory.channels (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, slug text UNIQUE NOT NULL, title text NOT NULL);
CREATE TABLE IF NOT EXISTS ai_media_factory.episodes (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, channel_id bigint NOT NULL REFERENCES ai_media_factory.channels(id),
 slug text NOT NULL, title text NOT NULL, format text NOT NULL CHECK(format IN ('short','long')),
 editorial_state text NOT NULL DEFAULT 'DRAFT' CHECK(editorial_state IN ('DRAFT','REVIEW','READY','PUBLISHED')),
 UNIQUE(channel_id,slug));
CREATE TABLE IF NOT EXISTS ai_media_factory.jobs (
 id uuid PRIMARY KEY, idempotency_key text UNIQUE NOT NULL, kind text NOT NULL CHECK(kind='render_curl_demo'),
 state text NOT NULL DEFAULT 'queued' CHECK(state IN ('queued','running','succeeded','failed')),
 attempts integer NOT NULL DEFAULT 0, max_attempts integer NOT NULL DEFAULT 3 CHECK(max_attempts BETWEEN 1 AND 5),
 available_at timestamptz NOT NULL DEFAULT now(), lease_token uuid, lease_until timestamptz,
 result jsonb, error text, created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
 CHECK ((state='running') = (lease_token IS NOT NULL AND lease_until IS NOT NULL)));
CREATE INDEX IF NOT EXISTS jobs_queue_idx ON ai_media_factory.jobs(state,available_at,created_at);
CREATE TABLE IF NOT EXISTS ai_media_factory.job_runs (
 job_id uuid NOT NULL REFERENCES ai_media_factory.jobs(id), attempt integer NOT NULL, token uuid NOT NULL UNIQUE,
 started_at timestamptz NOT NULL DEFAULT now(), finished_at timestamptz,
 outcome text CHECK(outcome IN ('succeeded','failed','expired')), error text, PRIMARY KEY(job_id,attempt));
CREATE TABLE IF NOT EXISTS ai_media_factory.assets (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, sha256 text UNIQUE NOT NULL CHECK(sha256 ~ '^[0-9a-f]{64}$'),
 relative_path text NOT NULL, kind text NOT NULL, source text NOT NULL, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS ai_media_factory.licenses (
 asset_id bigint PRIMARY KEY REFERENCES ai_media_factory.assets(id), provider text NOT NULL,
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','verified','rejected')),
 evidence_ref text, generated_at timestamptz, reviewed_at timestamptz,
 CHECK(status <> 'verified' OR (evidence_ref IS NOT NULL AND reviewed_at IS NOT NULL)));
CREATE TABLE IF NOT EXISTS ai_media_factory.video_metrics (
 episode_id bigint NOT NULL REFERENCES ai_media_factory.episodes(id), observed_at timestamptz NOT NULL,
 views bigint CHECK(views>=0), watch_minutes numeric CHECK(watch_minutes>=0), subscribers bigint,
 source text NOT NULL, PRIMARY KEY(episode_id,observed_at));
COMMIT;
