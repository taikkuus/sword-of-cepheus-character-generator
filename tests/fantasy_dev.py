"""Local fantasy-only harness for the historical HTTP and save tests."""
from fastapi import FastAPI

from app.soc2 import router as legacy
from app.soc2_browser import router as browser
from app.fantasy import static

app = FastAPI()
app.state.soc2_legacy_saves = True
app.include_router(legacy)
app.include_router(browser)
app.add_api_route("/static/{asset:path}", static)
