-- Apply inside a transaction after checking the active release and the backup.
DO $$
BEGIN
 IF current_database() NOT IN ('projects','amf_test')
 OR NOT EXISTS (SELECT FROM pg_constraint WHERE conrelid='ai_media_factory.jobs'::regclass
 AND conname='jobs_kind_check' AND pg_get_constraintdef(oid) =
 'CHECK ((kind = ANY (ARRAY[''render_curl_demo''::text, ''workout_fullbody''::text, ''workout_hombros''::text])))')
 THEN RAISE EXCEPTION 'Unexpected queue schema'; END IF;
END $$;
ALTER TABLE ai_media_factory.jobs ADD COLUMN recipe jsonb,
 DROP CONSTRAINT jobs_kind_check,
 ADD CONSTRAINT jobs_kind_check CHECK (
  (kind IN ('render_curl_demo','workout_fullbody','workout_hombros') AND recipe IS NULL)
  OR (kind='workout_custom' AND recipe IS NOT NULL AND jsonb_typeof(recipe)='object')
 );
