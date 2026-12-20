import threading
from contextlib import asynccontextmanager
from datetime import datetime, timezone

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
        stop = threading.Event()

        def scheduler():
            # Automatic P-06 escalation: the backend checks overdue
            # approvals itself, including any left overdue by a restart.
            from sqlalchemy.orm import Session
            from .services import escalation
            while not stop.is_set():
                try:
                    with Session(bind) as session, audit.transaction(session):
                        escalation.scan(session, datetime.now(timezone.utc).replace(tzinfo=None))
                except Exception:
                    pass  # next tick retries; scan is idempotent
                stop.wait(config.ESCALATION_SCAN_SECONDS)

        thread = threading.Thread(target=scheduler, daemon=True, name="escalation-scheduler")
        thread.start()
        yield
        stop.set()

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
        return {"dataset": "CodeBharat 2026 PS2 / Meridian", "status": "ok", "database": "connected", "policy_count": count,
                "kit_directory_present": config.DATA_DIR.is_dir()}

    return app


app = create_app()