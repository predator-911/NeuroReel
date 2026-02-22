"""
Dashboard entrypoint: FastAPI app created by api layer.
Backward-compatible: uvicorn neuroreel.dashboard.app:app
"""

from neuroreel.api.app import create_app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    from neuroreel.core.config import get_settings
    s = get_settings()
    uvicorn.run(app, host=s.dashboard_host, port=s.dashboard_port)
