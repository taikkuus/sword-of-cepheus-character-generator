"""Standalone Fantasy Lifepath ASGI entry point."""
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, RedirectResponse

from app.soc2 import pages
from app.soc2_browser import router

app = FastAPI(title="Fantasy Lifepath", docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(pages)
app.include_router(router)

ASSETS = {
    "css/style.css", "css/soc2.css", "js/soc2.js", "js/soc2-storage.js",
    "js/soc2-details.js", "js/soc2-settings.js", "js/soc2-library.js",
}
STATIC = Path(__file__).parent / "static"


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
