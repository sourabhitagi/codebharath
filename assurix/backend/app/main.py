from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from . import config, db, errors
from .services import audit
from .routes import analytics, reference, requests, sandbox, steps, system


def create_app(bind=db.engine):
    @asynccontextmanager
    async def lifespan(app):
        db.initialize(bind)
        yield

    app = FastAPI(title="ASSURIX", lifespan=lifespan)
    app.state.bind = bind
    app.include_router(audit.router)
    app.include_router(requests.router)
    app.include_router(steps.router)
    app.include_router(sandbox.router)
    app.include_router(analytics.router)
    app.include_router(system.router)
    app.include_router(reference.router)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["GET", "POST"], allow_headers=["*"],
    )
    errors.register(app)

    @app.get("/health")
    def health():
        with bind.connect() as conn:
            count = conn.scalar(text("SELECT count(*) FROM policies"))
        return {"status": "ok", "database": "connected", "policy_count": count,
                "kit_directory_present": config.DATA_DIR.is_dir()}

    return app


app = create_app()