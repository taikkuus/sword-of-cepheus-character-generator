"""Fantasy HTML views and notices for the optional HTTP service."""
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.templating import Jinja2Templates

from app.engine import soc2_presentation as presentation
from app.fantasy_meta import VERSION

pages = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
templates.env.globals.update(
    fantasy_version=VERSION,
    project_url="https://github.com/taikkuus/sword-of-cepheus-character-generator",
    route=lambda path="": "/soc2" + ("/" + path if path else ""),
    asset=lambda path: "/static/" + path,
    browser_rules=False,
)
NOTICE_ROOT = Path(__file__).resolve().parents[1]
NOTICES = {
    "software": NOTICE_ROOT / "LICENSE",
    "ogl": NOTICE_ROOT / "licenses/OGL-1.0a.txt",
    "rules": NOTICE_ROOT / "licenses/RULES-CONTENT.md",
}


@pages.get("/soc2", response_class=HTMLResponse)
def page(request: Request):
    return templates.TemplateResponse(request, "soc2.html", {
        "catalog": presentation.catalog(),
        "legacy_saves": getattr(request.app.state, "soc2_legacy_saves", False),
    })


@pages.get("/soc2/settings", response_class=HTMLResponse)
def settings_page(request: Request):
    return templates.TemplateResponse(request, "soc2-settings.html")


@pages.get("/soc2/about", response_class=HTMLResponse)
def about_page(request: Request):
    return templates.TemplateResponse(request, "soc2-about.html")


@pages.get("/soc2/help", response_class=HTMLResponse)
def help_page(request: Request):
    return templates.TemplateResponse(request, "soc2-help.html")


@pages.get("/soc2/notices/{notice}")
def license_notice(notice: str):
    path = NOTICES.get(notice)
    if path is None:
        raise HTTPException(404)
    return FileResponse(path, media_type="text/plain; charset=utf-8")
