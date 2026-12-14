import os
from pathlib import Path
import psycopg
if __name__=='__main__':
    with psycopg.connect(os.environ['AMF_MIGRATION_URL'],autocommit=True,connect_timeout=5) as conn:
        name=conn.execute('SELECT current_database()').fetchone()[0]
        if name!='proyectos':
            raise SystemExit('Refusing migration outside proyectos')
        conn.execute(Path('database/migrations/001_core.sql').read_text())
    print('Migration applied: proyectos.ai_media_factory')
