-- Run inside a transaction in projects or isolated amf_test only.
DO $$
BEGIN
 IF current_database() NOT IN ('projects','amf_test')
    OR NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid='ai_media_factory.jobs'::regclass
       AND conname='jobs_kind_check' AND pg_get_constraintdef(oid) = 'CHECK ((kind = ''render_curl_demo''::text))')
 THEN RAISE EXCEPTION 'Unexpected database or job constraint'; END IF;
END $$;
ALTER TABLE ai_media_factory.jobs DROP CONSTRAINT jobs_kind_check,
 ADD CONSTRAINT jobs_kind_check CHECK(kind IN ('render_curl_demo','workout_fullbody','workout_hombros'));
