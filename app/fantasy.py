"""Standalone Fantasy Lifepath ASGI entry point."""
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import FileResponse, RedirectResponse

from starlette.exceptions import HTTPException as StarletteHTTPException

from app.fantasy_meta import VERSION
from app.soc2_pages import pages, templates
from app.soc2_browser import router

app = FastAPI(title="Fantasy Lifepath", version=VERSION, docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(pages)
app.include_router(router)

ASSETS = {
    "fantasy-lifepath.png", "css/style.css", "css/soc2.css", "js/soc2.js", "js/soc2-storage.js",
    "js/soc2-details.js", "js/soc2-settings.js", "js/soc2-library.js",
}
STATIC = Path(__file__).parent / "static"
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; "
       "base-uri 'none'; frame-ancestors 'none'; form-action 'self'")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = CSP
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/soc2/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(StarletteHTTPException)
async def page_error(request: Request, error: StarletteHTTPException):
    if (error.status_code == 404 and "text/html" in request.headers.get("accept", "")
            and not request.url.path.startswith(("/api/", "/static/"))):
        return templates.TemplateResponse(request, "soc2-not-found.html", status_code=404)
    return await http_exception_handler(request, error)


@app.get("/", include_in_schema=False)
def index():
    return RedirectResponse("/soc2")


@app.get("/healthz")
def health():
    return {"status": "ok"}


@app.get("/static/{asset:path}")
def static(asset: str):
    if asset not in ASSETS:
        raise HTTPException(404)
    return FileResponse(STATIC / asset)
