"""ASGI application. The dashboard is a local SPA served from this API."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from heart_platform.api.routes import router
from heart_platform.core.settings import get_settings
from heart_platform.db.models import Base
from heart_platform.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    if get_settings().auto_create_tables:
        Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title="Contactless Health Research Platform",
    description="Research/wellness prototype only, not a medical device or diagnostic tool.",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins.split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
    allow_credentials=False,
)
app.include_router(router)
static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", include_in_schema=False)
def web_ui():
    return FileResponse(static_dir / "index.html", headers={
        "Cache-Control": "no-store",
        "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer",
    })
