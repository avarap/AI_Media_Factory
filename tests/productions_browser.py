"""Run via python tests/productions_browser.py with Playwright and Chromium."""
from pathlib import Path
import shutil
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1] / "factory"
jobs = [dict(id=str(n), title=f"Sesión {n}", kind="short_template",
             state="failed" if n == 52 else "succeeded", digest=str(n),
             created_at="2026-12-17T01:00:00Z") for n in range(53)]
files = [dict(id=str(n), name=f"Reto {n}", folder="Técnica" if n else "Archivo", bytes=555,
              modified="2026-12-18T01:00:00Z") for n in (0, 100, 101)]
responses = {"/v1/session": {"connected": True}, "/ready": {}, "/v1/jobs/short-templates": [], "/v1/jobs/short": {}, "/catalog": {},
             "/v1/jobs/productions/list": jobs,
             "/v1/jobs/filebrowser/videos": {"items": files, "available": True}}


def route(req):
    path = urlsplit(req.request.url).path
    if path in responses:
        req.fulfill(json=responses[path])
    elif path == "/":
        req.fulfill(path=ROOT / "dashboard.html")
    elif path.startswith("/studio/"):
        req.fulfill(path=ROOT / Path(path).name)
    else:
        req.abort()


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.route("**/*", route)
    page.goto("http://studio.test/")
    page.wait_for_selector("#access:enabled", timeout=4000)
    page.click("#shortGenerate", timeout=4000)
    page.select_option("#voice", "vox-es", timeout=4000)
    expect(page.locator("#shortInfo")).to_contain_text("12 s")
    page.select_option("#reps", "4")
    expect(page.locator("#voice")).to_have_value("es")
    page.select_option("#reps", "3")
    page.select_option("#voice", "vox-en")
    with page.expect_request("**/v1/jobs/short", timeout=4000) as pending:
        page.get_by_text("Generar reto", exact=True).click()
    assert pending.value.post_data_json["recipe"]["vox"] == "en"
    count = page.locator("#prodCount")
    expect(count).to_have_text("1–10 de 55 · Página 1 de 6")
    expect(page.locator(".job h3").first).to_have_text("Reto 100")
    page.select_option("#prodSize", "50")
    page.click("#prodNext")
    expect(page.locator(".job")).to_have_count(5)
    expect(page.locator("#prodNext")).to_be_disabled()
    page.select_option("#prodFolder", "Archivo")
    expect(page.locator(".job h3")).to_have_text("Sesión 0")
    page.click("#prodClear")
    page.fill("#prodQuery", "TECNICA")
    expect(page.locator(".job")).to_have_count(2)
    page.select_option("#prodOrigin", "Estudio")
    expect(count).to_have_text("Sin resultados")
    page.click("#prodClear")
    page.select_option("#prodState", "failed")
    expect(page.locator(".job h3")).to_have_text("Sesión 52")
    page.fill("#prodQuery", "sesion")
    expect(page.locator(".job")).to_have_count(1)
    page.click("#prodClear")
    page.set_viewport_size({"width": 375, "height": 760})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    files.pop()
    page.click("#refresh")
    expect(count).to_have_text("1–50 de 54 · Página 1 de 2")
    assert not errors, errors
    browser.close()
