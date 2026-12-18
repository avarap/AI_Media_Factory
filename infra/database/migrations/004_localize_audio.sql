-- Manual migration, only after backup and review; apply in a transaction.
DO $$
BEGIN
 IF current_database() NOT IN ('projects','amf_test')
 OR NOT EXISTS (SELECT FROM pg_constraint
 WHERE conrelid='ai_media_factory.jobs'::regclass AND conname='jobs_kind_check'
 AND pg_get_constraintdef(oid) LIKE '%workout_custom%'
 AND pg_get_constraintdef(oid) NOT LIKE '%localize_audio%')
 THEN RAISE EXCEPTION 'Unexpected queue schema'; END IF;
END $$;
ALTER TABLE ai_media_factory.jobs DROP CONSTRAINT jobs_kind_check,
 ADD CONSTRAINT jobs_kind_check CHECK (
  (kind IN ('render_curl_demo','workout_fullbody','workout_hombros') AND recipe IS NULL)
  OR (kind IN ('workout_custom','localize_audio') AND recipe IS NOT NULL AND jsonb_typeof(recipe)='object')
 );
