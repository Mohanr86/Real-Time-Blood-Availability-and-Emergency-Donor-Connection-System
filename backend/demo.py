"""One-process public simulation. Deliberately excludes operational accounts and data."""

import asyncio
import os
import secrets
import tempfile
import time
from contextlib import asynccontextmanager
from datetime import date, timedelta
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Request, WebSocket
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool
from starlette.concurrency import run_in_threadpool

from . import main as core
from .db import Base, User, add, event, rows, session_engine, transaction

if core.pg or os.environ.get("DATABASE_URL") != "sqlite://":
    raise RuntimeError("Use the separate disposable demo configuration")

ROLES = ("patient", "hospital", "bank", "donor", "admin")
COOKIE = "lifelink_demo"
TTL = 7200
rooms = {}
folder = tempfile.TemporaryDirectory(prefix="lifelink-")
training = asyncio.Semaphore(1)


def seed():
    with transaction() as s:
        people = {}
        for role in ROLES:
            extra = {}
            if role in ("bank", "hospital"):
                extra = dict(
                    city="Chennai · Simulation",
                    phone="Demo only",
                    document=core.seal("Fictional"),
                    lat=13.08,
                    lon=80.27,
                )
            if role == "donor":
                extra = dict(
                    group="O+",
                    available=True,
                    consent=True,
                    limit=5,
                    point=core.seal("13.08,80.27"),
                    push=False,
                )
            people[role] = add(
                s,
                User,
                name="Demo " + role.title(),
                role=role,
                email=role + "@example.invalid",
                active=True,
                verified=True,
                password="",
                session="",
                **extra,
            )
        bank = people["bank"]
        t = core.now()
        label = core.execute(
            s,
            bank,
            "stock",
            core.Form(
                group="O+",
                component="Plasma",
                collected=t - 86400,
                expires=t + 86400 * 30,
                code="DEMO-01",
            ),
        )
        event(s, bank["id"], "stock", label)
        case = core.execute(
            s,
            people["patient"],
            "request",
            core.Form(
                group="O+",
                component="Plasma",
                hospital=people["hospital"]["id"],
                count=2,
                due=t + 7 * 86400,
                ref="DEMO-REQUEST",
            ),
        )
        event(s, people["patient"]["id"], "request", case)
        core.reconcile(s)


def run_tick(engine):
    token = session_engine.set(engine)
    try:
        core.tick()
    finally:
        session_engine.reset(token)


async def maintain():
    while True:
        await asyncio.sleep(5)
        for sid, (engine, expiry) in list(rooms.items()):
            if expiry < time.monotonic():
                rooms.pop(sid, None)
                engine.dispose()
                Path(engine.url.database).unlink(missing_ok=True)
            else:
                await run_in_threadpool(run_tick, engine)


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(maintain())
    yield
    task.cancel()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/healthz")
def health():
    return {"status": "ok"}


@app.middleware("http")
async def isolate(req: Request, call_next):
    if not req.url.path.startswith("/api/"):
        return await call_next(req)

    async def protected(request):
        path = request.url.path
        if (
            request.method == "POST"
            and request.headers.get("content-type", "").split(";")[0]
            != "application/json"
        ):
            return JSONResponse({"detail": "JSON required"}, 415)
        if path.startswith("/api/auth/") and path != "/api/auth/refresh":
            return JSONResponse({"detail": "Use the demo role picker"}, 403)
        if path.split("/")[-1] in {
            "inviteStaff",
            "changePassword",
            "delete",
            "removeStaff",
        }:
            return JSONResponse({"detail": "Disabled in the public demo"}, 403)
        sid = request.cookies.get(COOKIE)
        fresh = sid not in rooms
        if fresh:
            if path != "/api/demo" or request.method != "POST":
                return JSONResponse({"detail": "Demo ended. Pick a role again."}, 401)
            if len(rooms) >= 100:
                return JSONResponse({"detail": "Demo is busy. Try again later."}, 503)
            sid = secrets.token_urlsafe(32)
            engine = create_engine(
                "sqlite:///" + str(Path(folder.name) / (sid + ".db")),
                poolclass=NullPool,
            )
            Base.metadata.create_all(engine)
            rooms[sid] = (engine, time.monotonic() + TTL)
        engine = rooms[sid][0]
        token = session_engine.set(engine)
        try:
            if fresh:
                await run_in_threadpool(seed)
            if path == "/api/actions/forecast":
                async with training:
                    response = await call_next(request)
            else:
                response = await call_next(request)
            if fresh:
                response.set_cookie(
                    COOKIE,
                    sid,
                    httponly=True,
                    samesite="strict",
                    secure=request.url.hostname not in {"localhost", "127.0.0.1"},
                    max_age=TTL,
                )
            return response
        finally:
            session_engine.reset(token)

    return await core.limit(req, protected)


@app.post("/api/demo")
def choose(f: core.Form):
    with transaction() as s:
        user = next(
            (u for u in rows(s, User) if u["role"] == f.role and u["active"]), None
        )
        core.check(
            user,
            "Choose an active role. An administrator can restore suspended accounts.",
        )
        return core.tokens(user)


@app.websocket("/ws")
async def updates(ws: WebSocket):
    sid = ws.cookies.get(COOKIE)
    if sid not in rooms:
        await ws.close()
        return
    engine, expiry = rooms[sid]
    token = session_engine.set(engine)
    try:
        await asyncio.wait_for(core.updates(ws), max(0, expiry - time.monotonic()))
    except TimeoutError:
        await ws.close()
    finally:
        session_engine.reset(token)


app.post("/api/auth/{action}")(core.account)


@app.post("/api/actions/{action}")
def actions(action: str, f: core.Form, token: Annotated[str, Depends(core.bearer)]):
    if action == "forecast":
        f.csv = "date,demand,inventory,shortage,expiring\n" + "".join(
            f"{date.today() - timedelta(days=i)},{i % 7 + 2},15,0,1\n"
            for i in range(125, 0, -1)
        )
    if action == "preferences":
        f.push = False
        f.lat, f.lon = 13.08, 80.27
    return core.mutate(action, f, token)


app.get("/api/dashboard")(core.dashboard)
app.mount("/", StaticFiles(directory=os.environ["LIFELINK_STATIC"], html=True))
