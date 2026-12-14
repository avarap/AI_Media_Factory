import os
import secrets
from pathlib import Path
from uuid import UUID
from typing import Literal
from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel, Field
from factory import db

app=FastAPI(title='AMF internal API',docs_url=None,redoc_url=None,openapi_url=None)
ROOT=Path(os.environ.get('AMF_OUTPUT_DIR','/app/out')).resolve()

def authorize(authorization: str = Header(default='')):
    token=os.environ.get('AMF_API_TOKEN','')
    if len(token)<32: raise HTTPException(503,'API token not configured')
    if not secrets.compare_digest(authorization.encode(),('Bearer '+token).encode()):
        raise HTTPException(401,'Unauthorized')

class DemoRequest(BaseModel):
    idempotency_key: str=Field(min_length=8,max_length=128,pattern=r'^[A-Za-z0-9._:-]+$')

def public(row):
    return {k:v for k,v in row.items() if k not in ('lease_token','lease_until')}

@app.get('/health')
def health():
    return {'status':'ok'}

@app.get('/ready')
def ready():
    try:
        with db.connection() as conn:
            conn.execute('SELECT id FROM ai_media_factory.jobs LIMIT 1')
    except Exception:
        raise HTTPException(503,'Database unavailable')
    return {'status':'ready'}

@app.get('/',response_class=HTMLResponse)
def dashboard():
    return HTMLResponse(Path(__file__).with_name('dashboard.html').read_text(),headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; media-src blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"})

@app.post('/v1/jobs/render-demo',dependencies=[Depends(authorize)],status_code=202)
def enqueue(request: DemoRequest):
    row=db.enqueue(request.idempotency_key)
    if row.get('kind','render_curl_demo')!='render_curl_demo':
        raise HTTPException(409,'Key already used for a different recipe')
    return public(row)

@app.post('/v1/jobs/workout/{recipe}',dependencies=[Depends(authorize)],status_code=202)
def workout(recipe: Literal['fullbody','hombros'], request: DemoRequest):
    kind='workout_'+recipe
    row=db.enqueue(request.idempotency_key,kind)
    if row['kind']!=kind:
        raise HTTPException(409,'Key already used for a different recipe')
    return public(row)

@app.get('/v1/jobs',dependencies=[Depends(authorize)])
def jobs():
    return [public(r) for r in db.recent()]

@app.get('/v1/jobs/{job_id}',dependencies=[Depends(authorize)])
def status(job_id: UUID):
    row=db.status(job_id)
    if row is None: raise HTTPException(404,'Job not found')
    return public(row)

@app.get('/v1/jobs/{job_id}/preview',dependencies=[Depends(authorize)])
def preview(job_id: UUID):
    row=db.status(job_id)
    if not row or row['state']!='succeeded': raise HTTPException(404,'Preview unavailable')
    path=(ROOT/row['result']['path']).resolve()
    if not path.is_relative_to(ROOT/str(job_id)) or path.suffix!='.mp4' or not path.is_file():
        raise HTTPException(404,'Preview unavailable')
    return FileResponse(path,media_type='video/mp4',headers={'Cache-Control':'no-store'})
