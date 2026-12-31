"""Same-origin deployment of the authenticated app with a shared PostgreSQL DB."""
import os
from contextlib import asynccontextmanager

from fastapi.staticfiles import StaticFiles
from sqlalchemy import text


def database_url(value):
    for prefix in ("postgres://", "postgresql://"):
        if value.startswith(prefix):
            value = "postgresql+psycopg://" + value[len(prefix):]
    if not value.startswith("postgresql+psycopg://"):
        raise RuntimeError("Live deployment requires a persistent PostgreSQL DATABASE_URL")
    return value


def create_app():
    # Normalize before importing db/main, which create the SQLAlchemy engine.
    os.environ["DATABASE_URL"] = database_url(os.environ.get("DATABASE_URL", ""))
    from . import main as core

    if not core.pg:
        raise RuntimeError("Live deployment must use PostgreSQL")

    @asynccontextmanager
    async def lifespan(app):
        async with core.lifespan(app):
            # Serialized with all other writers; never reset an existing admin.
            with core.transaction() as session:
                if not any(u["role"] == "admin" for u in core.rows(session, core.User)):
                    email = os.environ.get("LIFELINK_ADMIN_EMAIL", "")
                    password = os.environ.get("LIFELINK_ADMIN_PASSWORD", "")
                    if "@" not in email or len(password) < 12:
                        raise RuntimeError("Set initial administrator email and a 12+ character password in Render secrets")
                    core.register(session, core.Form(role="admin", name="Administrator", email=email, password=password), True)
            yield

    app = core.app
    app.router.lifespan_context = lifespan

    @app.get("/healthz", include_in_schema=False)
    def health():
        with core.transaction(False) as session:
            session.execute(text("SELECT 1"))
        return {"status": "ok"}

    @app.middleware("http")
    async def headers(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["X-Frame-Options"] = "DENY"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    app.mount("/", StaticFiles(directory=os.environ["LIFELINK_STATIC"], html=True))
    return app
