-- Only for the disposable Compose cluster.
DO $$
BEGIN
  IF current_database() <> 'amf_test' THEN
    RAISE EXCEPTION 'Expected amf_test';
  END IF;
  CREATE ROLE amf_runtime LOGIN;
END $$;
