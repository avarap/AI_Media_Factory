import os
import secrets
from threading import Lock
from time import monotonic
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field

from factory import catalog, db, screening, references
from factory.gallery import gallery
from factory.routines import Routine
from factory.localization import LocalizationRecipe
from factory.short_jobs import ShortSelection, snapshot, templates

app = FastAPI(title="AMF internal API", docs_url=None, redoc_url=None, openapi_url=None)
ROOT = Path(os.environ.get("AMF_OUTPUT_DIR", "/app/out")).resolve()


COOKIE = "amf_studio"
TTL = 7 * 86400
sessions: dict[str, float] = {}
lock = Lock()


def bearer(authorization: str):
    token = os.environ.get("AMF_API_TOKEN", "")
    if len(token) < 32:
        raise HTTPException(503, "API token not configured")
    if not secrets.compare_digest(authorization.encode(), ("Bearer " + token).encode()):
        raise HTTPException(401, "Unauthorized")


def studio_request(request: Request):
    # Custom header requires a preflight across origins. No CORS is enabled.
    if request.headers.get("X-AMF-Studio") != "1":
        raise HTTPException(403, "Studio header required")


def valid_session(request: Request):
    with lock:
        return sessions.get(request.cookies.get(COOKIE, ""), 0) > monotonic()


def authorize(request: Request, authorization: str = Header(default="")):
    if authorization:
        return bearer(authorization)
    if not valid_session(request):
        raise HTTPException(401, "Unauthorized")
    studio_request(request)


@app.post("/v1/session", dependencies=[Depends(studio_request)])
def login(request: Request, response: Response, authorization: str = Header(default="")):
    bearer(authorization)
    sid = secrets.token_urlsafe(32)
    with lock:
        now = monotonic()
        sessions.pop(request.cookies.get(COOKIE, ""), None)
        for key in list(sessions):
            if sessions[key] <= now:
                del sessions[key]
        if len(sessions) >= 128:
            raise HTTPException(429, "Session limit")
        sessions[sid] = now + TTL
    response.set_cookie(COOKIE, sid, max_age=TTL, httponly=True, samesite="strict",
                        secure=request.url.scheme == "https", path="/v1")
    response.headers["Cache-Control"] = "no-store"
    return {"connected": True}


@app.get("/v1/session", dependencies=[Depends(studio_request)])
def session_status(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return {"connected": valid_session(request)}


@app.delete("/v1/session", dependencies=[Depends(studio_request)])
def logout(request: Request, response: Response):
    with lock:
        sessions.pop(request.cookies.get(COOKIE, ""), None)
    response.delete_cookie(COOKIE, path="/v1", httponly=True, samesite="strict")
    return {"connected": False}


class DemoRequest(BaseModel):
    idempotency_key: str = Field(
        min_length=8, max_length=128, pattern=r"^[A-Za-z0-9._:-]+$"
    )


def public(row):
    return {k: v for k, v in row.items() if k not in ("lease_token", "lease_until")}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    try:
        with db.connection() as conn:
            conn.execute("SELECT id FROM ai_media_factory.jobs LIMIT 1")
    except (db.psycopg.Error, KeyError):
        raise HTTPException(503, "Database unavailable")
    return {"status": "ready"}


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return HTMLResponse(
        Path(__file__).with_name("dashboard.html").read_text(),
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": (
                "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                f"img-src 'self' data: {references.GIF_ROOT}; connect-src 'self'; "
                "media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
            ),
        },
    )


app.get("/gallery/{move}")(gallery)


@app.get("/catalog")
def catalog_moves():
    return catalog.approved_moves()


@app.get("/studio/{asset}")
def asset(asset: Literal["studio.css", "studio.js", "references.js"]):
    return FileResponse(
        Path(__file__).with_name(asset), headers={"Cache-Control": "no-cache"}
    )


@app.post("/v1/jobs/custom/preview", dependencies=[Depends(authorize)])
def preview_routine(recipe: Routine):
    from factory.routines import compile_routine
    return compile_routine(recipe)


class StudioRequest(DemoRequest):
    recipe: Routine


@app.post("/v1/jobs/custom", dependencies=[Depends(authorize)], status_code=202)
def custom(request: StudioRequest):
    recipe = request.recipe.model_dump()
    if recipe["hud"] == "classic":
        recipe.pop("hud")
    row = db.enqueue(request.idempotency_key, "workout_custom", recipe)
    if row["kind"] != "workout_custom" or row["recipe"] != recipe:
        raise HTTPException(409, "Key already used for a different recipe")
    return public(row)


class ShortRequest(DemoRequest):
    recipe: ShortSelection


@app.get("/v1/jobs/short-templates", dependencies=[Depends(authorize)])
def short_templates(response: Response):
    from factory.short_jobs import coach_available
    response.headers["X-AMF-Coach"] = "1" if coach_available() else "0"
    return templates()


@app.post("/v1/jobs/short", dependencies=[Depends(authorize)], status_code=202)
def short(request: ShortRequest):
    try:
        recipe = snapshot(request.recipe)
    except ValueError as exc:
        raise HTTPException(422, "Invalid challenge") from exc
    row = db.enqueue(request.idempotency_key, "short_template", recipe)
    if row["kind"] != "short_template" or row["recipe"] != recipe:
        raise HTTPException(409, "Key already used for a different recipe")
    return public(row)


class LocalizationRequest(DemoRequest):
    recipe: LocalizationRecipe


@app.post("/v1/jobs/localize-audio", dependencies=[Depends(authorize)], status_code=202)
def localize_audio(request: LocalizationRequest):
    recipe = request.recipe.model_dump()
    row = db.enqueue(request.idempotency_key, "localize_audio", recipe)
    if row["kind"] != "localize_audio" or row["recipe"] != recipe:
        raise HTTPException(409, "Key already used for a different recipe")
    return public(row)


@app.post("/v1/jobs/render-demo", dependencies=[Depends(authorize)], status_code=202)
def enqueue(request: DemoRequest):
    row = db.enqueue(request.idempotency_key)
    if row.get("kind", "render_curl_demo") != "render_curl_demo":
        raise HTTPException(409, "Key already used for a different recipe")
    return public(row)


@app.post(
    "/v1/jobs/workout/{recipe}", dependencies=[Depends(authorize)], status_code=202
)
def workout(recipe: Literal["fullbody", "hombros"], request: DemoRequest):
    kind = "workout_" + recipe
    row = db.enqueue(request.idempotency_key, kind)
    if row["kind"] != kind:
        raise HTTPException(409, "Key already used for a different recipe")
    return public(row)


@app.get("/v1/jobs/productions/list", dependencies=[Depends(authorize)])
def production_list():
    return db.productions()


@app.get("/v1/jobs", dependencies=[Depends(authorize)])
def jobs():
    return [public(r) for r in db.recent()]


@app.get("/v1/jobs/{job_id}", dependencies=[Depends(authorize)])
def status(job_id: UUID):
    row = db.status(job_id)
    if row is None:
        raise HTTPException(404, "Job not found")
    return public(row)


@app.get("/v1/jobs/{job_id}/preview", dependencies=[Depends(authorize)])
def preview(job_id: UUID):
    row = db.status(job_id)
    if not row or row["state"] != "succeeded":
        raise HTTPException(404, "Preview unavailable")
    path = (ROOT / row["result"]["path"]).resolve()
    if (
        not path.is_relative_to(ROOT / str(job_id))
        or path.suffix != ".mp4"
        or not path.is_file()
    ):
        raise HTTPException(404, "Preview unavailable")
    return FileResponse(
        path, media_type="video/mp4", headers={"Cache-Control": "no-store"}
    )


class ScreeningReviewRequest(BaseModel):
    status: Literal["pending", "approved", "needs_fix"]
    note: str = Field(default="", max_length=500)
    tags: list[str] = Field(default_factory=list, max_length=8)


@app.get("/v1/screening", dependencies=[Depends(authorize)])
def screening_list():
    return screening.list_clips()


@app.get("/v1/screening/references", dependencies=[Depends(authorize)])
def reference_list(response: Response):
    response.headers["Cache-Control"] = "private, no-store"
    try:
        return references.index()
    except (OSError, ValueError, KeyError, TypeError):
        raise HTTPException(503, "Reference data unavailable")


@app.get("/v1/screening/references/{number}", dependencies=[Depends(authorize)])
def reference_detail(number: str, response: Response):
    response.headers["Cache-Control"] = "private, no-store"
    try:
        item = references.detail(number)
    except (OSError, ValueError, KeyError, TypeError):
        raise HTTPException(503, "Reference data unavailable")
    if item is None:
        raise HTTPException(404, "Reference not found")
    return item


@app.get("/v1/screening/video/{filename}")
def screening_video(request: Request, filename: str, authorization: str = Header(default=""),
                    side: Literal["L", "R"] = "R"):
    if authorization:
        bearer(authorization)
    elif not valid_session(request):
        raise HTTPException(401, "Unauthorized")
    path = screening.resolve_video(filename, side)
    if path is None:
        raise HTTPException(404, "Clip not found")
    return FileResponse(
        path, media_type="video/mp4", headers={"Cache-Control": "no-store"}
    )


@app.post("/v1/screening/promote", dependencies=[Depends(authorize)])
def screening_promote():
    return screening.promote_approved()


@app.post("/v1/screening/{clip_id}", dependencies=[Depends(authorize)])
def screening_review(clip_id: str, request: ScreeningReviewRequest):
    result = screening.save_review(clip_id, request.status, request.note, request.tags)
    if result is None:
        raise HTTPException(404, "Clip not found")
    return result



@app.get("/v1/jobs/filebrowser/videos", dependencies=[Depends(authorize)])
def filebrowser_videos():
    from factory.filebrowser import scan
    return scan()


@app.get("/v1/jobs/filebrowser/videos/{digest}", dependencies=[Depends(authorize)])
def filebrowser_preview(digest: str):
    from factory.filebrowser import video
    from fastapi.responses import StreamingResponse
    from starlette.background import BackgroundTask

    try:
        stream, length = video(digest)
    except OSError:
        raise HTTPException(404, "Refresh Filebrowser inventory")
    return StreamingResponse(iter(lambda: stream.read(256 * 1024), b""),
                             media_type="video/mp4", background=BackgroundTask(stream.close),
                             headers={"Content-Length": str(length), "Cache-Control": "no-store",
                                      "X-Content-Type-Options": "nosniff"})
