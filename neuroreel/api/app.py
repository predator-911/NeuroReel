"""
FastAPI application factory: routes, health, version, static assets.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from neuroreel import __version__
from neuroreel.api.routes import router, serve_dashboard_html
from neuroreel.api.schemas import health_dict


def create_app() -> FastAPI:
    app = FastAPI(
        title="NeuroReel AI Dashboard",
        version=__version__,
        description="Autonomous 3D short video pipeline — dashboard and API",
    )

    @app.get("/health")
    def health() -> dict:
        return health_dict()

    @app.get("/version")
    def version() -> dict:
        return {"version": __version__, "service": "neuroreel-dashboard"}

    app.include_router(router)

    static_dir = Path(__file__).resolve().parent.parent / "dashboard" / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    @app.get("/", response_class=HTMLResponse)
    def dashboard() -> HTMLResponse:
        return serve_dashboard_html()

    return app
