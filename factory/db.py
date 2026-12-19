import os
from contextlib import contextmanager
from uuid import uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


@contextmanager
def connection():
    with psycopg.connect(
        os.environ["DATABASE_URL"],
        row_factory=dict_row,
        connect_timeout=5,
        options="-c search_path=pg_catalog",
    ) as conn:
        yield conn


def enqueue(key, kind="render_curl_demo", recipe=None):
    with connection() as conn:
        row = conn.execute(
            """INSERT INTO ai_media_factory.jobs(id,idempotency_key,kind,recipe)
          VALUES (%s,%s,%s,%s) ON CONFLICT(idempotency_key) DO NOTHING RETURNING *""",
            (uuid4(), key, kind, Jsonb(recipe) if recipe is not None else None),
        ).fetchone()
        return (
            row
            or conn.execute(
                "SELECT * FROM ai_media_factory.jobs WHERE idempotency_key=%s", (key,)
            ).fetchone()
        )


def status(job_id):
    with connection() as conn:
        return conn.execute(
            "SELECT * FROM ai_media_factory.jobs WHERE id=%s", (job_id,)
        ).fetchone()


def productions():
    # Keep the existing 50-job API contract for workflow consumers.
    with connection() as conn:
        return conn.execute(
            """SELECT id, kind, state, created_at, recipe->>'title' AS title,
                      result->>'sha256' AS digest,
                      CASE WHEN kind='workout_custom' THEN recipe END AS recipe
               FROM ai_media_factory.jobs ORDER BY created_at DESC, id DESC"""
        ).fetchall()


def recent():
    with connection() as conn:
        return conn.execute(
            "SELECT * FROM ai_media_factory.jobs ORDER BY created_at DESC LIMIT 50"
        ).fetchall()


def claim():
    token = uuid4()
    with connection() as conn:
        conn.execute("""WITH expired AS (
          UPDATE ai_media_factory.jobs SET state=CASE WHEN attempts>=max_attempts THEN 'failed' ELSE 'queued' END,
            lease_token=NULL,lease_until=NULL,error='lease expired',updated_at=now(),available_at=now()
          WHERE state='running' AND lease_until<=now() RETURNING id,attempts
        ) UPDATE ai_media_factory.job_runs r SET finished_at=now(),outcome='expired',error='lease expired'
          FROM expired e WHERE r.job_id=e.id AND r.attempt=e.attempts""")
        row = conn.execute(
            """WITH candidate AS (
          SELECT id FROM ai_media_factory.jobs WHERE state='queued' AND available_at<=now() AND attempts<max_attempts
          ORDER BY created_at,id FOR UPDATE SKIP LOCKED LIMIT 1
        ) UPDATE ai_media_factory.jobs j SET state='running',attempts=j.attempts+1,lease_token=%s,
          lease_until=now()+CASE WHEN j.kind='render_curl_demo' THEN interval '5 minutes' ELSE interval '20 minutes' END,updated_at=now(),error=NULL
        FROM candidate c WHERE j.id=c.id RETURNING j.*""",
            (token,),
        ).fetchone()
        if row:
            conn.execute(
                "INSERT INTO ai_media_factory.job_runs(job_id,attempt,token) VALUES (%s,%s,%s)",
                (row["id"], row["attempts"], token),
            )
        return row


def finish(job_id, token, result=None, error=None):
    if (result is None) == (error is None):
        raise ValueError("provide exactly one outcome")
    with connection() as conn:
        row = conn.execute(
            """UPDATE ai_media_factory.jobs SET state=CASE WHEN %s THEN 'succeeded'
            WHEN attempts>=max_attempts THEN 'failed' ELSE 'queued' END,
          lease_token=NULL,lease_until=NULL, result=%s,error=%s,updated_at=now(),
          available_at=now()+interval '30 seconds'
          WHERE id=%s AND state='running' AND lease_token=%s AND lease_until>now()
          RETURNING attempts""",
            (
                error is None,
                Jsonb(result) if result is not None else None,
                error,
                job_id,
                token,
            ),
        ).fetchone()
        if not row:
            return False
        conn.execute(
            """UPDATE ai_media_factory.job_runs SET finished_at=now(),outcome=%s,error=%s
                     WHERE job_id=%s AND token=%s""",
            ("succeeded" if error is None else "failed", error, job_id, token),
        )
        return True
