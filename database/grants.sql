-- Run as schema owner/DBA after dedicated login amf_runtime has been created.
-- Do not run against a different database. No grants to other schemas.
BEGIN;
REVOKE ALL ON SCHEMA ai_media_factory FROM PUBLIC;
GRANT USAGE ON SCHEMA ai_media_factory TO amf_runtime;
GRANT SELECT, INSERT, UPDATE ON ai_media_factory.jobs, ai_media_factory.job_runs TO amf_runtime;
COMMIT;
-- Check inherited/PUBLIC grants in existing database separately.
-- Catalog/approval tables are not writable by the MVP runtime.
