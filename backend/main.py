import asyncio
import base64
import getpass
import hashlib
import math
import os
import secrets
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.fernet import Fernet
from fastapi import Depends, FastAPI, Header, HTTPException, Request, WebSocket
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.websockets import WebSocketDisconnect

from .db import (
    Alert,
    Case,
    Event,
    Report,
    Unit,
    User,
    add,
    event,
    init,
    pg,
    rows,
    transaction,
)
from .forecast import evaluate

key = os.environ["LIFELINK_KEY"]
if len(key) < 32:
    raise RuntimeError("Use a random 32-byte key")
cipher = Fernet(
    base64.urlsafe_b64encode(hashlib.sha256(("fields:" + key).encode()).digest())
)
hashpw = PasswordHasher()


def seal(v):
    return cipher.encrypt(v.encode()).decode()


def read(v):
    return cipher.decrypt(v.encode()).decode()


def check(ok, msg="Forbidden", code=403):
    if not ok:
        raise HTTPException(code, msg)


def valid(ok, msg="Check the entered details"):
    check(ok, msg, 422)


def find(s, model, id):
    obj = s.get(model, id)
    s.info.setdefault("refs", []).append(obj)
    check(obj, "Record unavailable", 404)
    return obj.data


def now():
    return int(time.time())


groups = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
components = [
    "Whole Blood",
    "Packed Red Blood Cells",
    "Platelets",
    "Plasma",
    "Cryoprecipitate",
]
radii = [float(x) for x in os.getenv("RADII", "5,10,25,50").split(",")]
interval = max(1, int(os.getenv("EXPAND_SECONDS", "300")))
hold = max(1, int(os.getenv("HOLD_SECONDS", "1800")))
stale = int(os.getenv("STALE_SECONDS", "86400"))
closed = ("Fulfilled", "Cancelled", "Rejected", "Expired")


def location(u):
    if u["role"] == "donor":
        return list(map(float, read(u["point"]).split(",")))
    return u["lat"], u["lon"]


def distance(s, a, b):
    lat, lon = location(a)
    y, x = location(b)
    if pg:
        return s.scalar(
            text(
                "SELECT ST_DistanceSphere(ST_MakePoint(:x,:y),ST_MakePoint(:lon,:lat))/1000"
            ),
            {"x": x, "y": y, "lon": lon, "lat": lat},
        )
    r = math.radians
    return 12742 * math.asin(
        min(
            1,
            math.sqrt(
                math.sin(r(lat - y) / 2) ** 2
                + math.cos(r(lat)) * math.cos(r(y)) * math.sin(r(lon - x) / 2) ** 2
            ),
        )
    )


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    email: str = Field("", max_length=180)
    newPassword: str = Field("", max_length=128)
    password: str = Field("", max_length=128)
    name: str = Field("", max_length=90)
    role: str = ""
    group: str = ""
    component: str = ""
    city: str = Field("", max_length=100)
    phone: str = Field("", max_length=25)
    document: str = Field("", max_length=160)
    consent: bool = False
    available: bool = False
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)
    hospital: str = ""
    ref: str = Field("", max_length=90)
    count: int = Field(1, ge=1, le=100)
    priority: str = ""
    due: int = 0
    code: str = Field("", max_length=60)
    collected: int = 0
    expires: int = 0
    id: str = ""
    unit: str = ""
    bank: str = ""
    csv: str = Field("", max_length=150000)
    refresh: str = Field("", max_length=1500)
    push: bool = False
    limit: int = Field(2, ge=1, le=5)

    def blood(self):
        valid(self.group in groups and self.component in components)

    def coords(self):
        valid(
            self.lat is not None and self.lon is not None,
            "Provide coordinates with permission",
        )

    def preferences(self):
        valid(self.group in groups)
        if self.consent:
            self.coords()
        return {
            "push": self.push and self.consent,
            "group": self.group,
            "consent": self.consent,
            "available": self.available and self.consent,
            "point": seal(f"{self.lat},{self.lon}") if self.consent else None,
            "limit": self.limit,
        }


def public(u):
    fields = ["id", "name", "role", "city", "verified", "active"]
    if u["role"] in ("bank", "hospital"):
        fields += ["lat", "lon", "phone"]
    return {k: u[k] for k in fields if k in u}


def lookup(s, email):
    return next((u for u in rows(s, User) if u["email"] == email.lower().strip()), None)


def register(s, f, admin=False):
    valid(f.role in (["admin"] if admin else ["donor", "patient", "hospital", "bank"]))
    valid(
        "@" in f.email and len(f.password) >= 10 and f.name.strip(),
        "Enter a name, email and 10+ character password",
    )
    check(not lookup(s, f.email), "Account unavailable", 409)
    org = f.role in ("bank", "hospital")
    extra = {}
    if org:
        f.coords()
        valid(
            f.document.strip() and f.phone.strip() and f.city.strip(),
            "Organization details required",
        )
        extra = {
            "document": seal(f.document),
            "lat": f.lat,
            "lon": f.lon,
            "phone": f.phone,
            "city": f.city,
        }
    if f.role == "donor":
        extra = f.preferences()
        if extra["push"]:
            extra["topic"] = seal("ll-" + secrets.token_hex(24))
    u = add(
        s,
        User,
        name=f.name,
        role=f.role,
        email=f.email.lower().strip(),
        password=hashpw.hash(f.password),
        active=True,
        verified=not org,
        session="",
        **extra,
    )
    event(s, u["id"], "registered", u["id"])
    return u


def tokens(u):
    u["session"] = secrets.token_hex(20)
    return {
        kind: jwt.encode(
            {"sub": u["id"], "kind": kind, "sid": u["session"], "exp": now() + seconds},
            key,
            algorithm="HS256",
        )
        for kind, seconds in [("access", 900), ("refresh", 604800)]
    }


def auth(s, token, kind="access"):
    try:
        data = jwt.decode(token, key, algorithms=["HS256"])
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Sign in again")
    u = find(s, User, data["sub"])
    check(
        data["kind"] == kind
        and u["active"]
        and u["verified"]
        and data["sid"] == u["session"],
        "Session expired",
        401,
    )
    if u.get("org"):
        org = find(s, User, u["org"])
        check(org["active"] and org["verified"], "Organization disabled", 401)
    return u


def principal(s, u):
    return find(s, User, u["org"]) if u.get("org") else u


def bearer(authorization: str = Header("")):
    return authorization.removeprefix("Bearer ")


def release(s, b, why):
    b.update(
        status="Expired" if b["expires"] <= now() else "Available", case="", until=0
    )
    event(s, "system", why, b["id"])


def change(s, c, status):
    if c["status"] != status:
        c.update(status=status, updated=now())
        event(s, "system", status, c["id"])


def reconcile(s):
    users = {u["id"]: u for u in rows(s, User)}
    units = rows(s, Unit)
    alerts = rows(s, Alert)
    cases = rows(s, Case)
    for b in units:
        if (
            b["status"] == "Available"
            and not b.get("warned")
            and now() - b["confirmed"] >= stale
        ):
            b["warned"] = True
            event(s, "system", "Confirmation overdue", b["id"])
        if (
            b["status"] in ("Available", "Reserved", "Quarantined")
            and b["expires"] <= now()
        ):
            release(s, b, "Expired")
        elif b["status"] == "Reserved" and b["until"] <= now():
            release(s, b, "Reservation elapsed")
    for c in sorted(cases, key=lambda x: (x["due"], x["created"])):
        cid = c["id"]
        if c["status"] == "Submitted" and c["due"] <= now():
            change(s, c, "Expired")
        related = [b for b in units if b["case"] == cid]
        sent = [b for b in related if b["status"] == "Issued"]
        received = sum(b["status"] == "Received" for b in related)
        reserved = [b for b in related if b["status"] == "Reserved"]
        c.update(received=received, reserved=len(reserved), issued=len(sent))
        if received == c["count"]:
            change(s, c, "Fulfilled")
        if c["due"] <= now() and c["status"] not in closed and not sent:
            change(s, c, "Expired")
        active = c["status"] not in (*closed, "Submitted") and c["due"] > now()
        if not active:
            for b in reserved:
                release(s, b, "Request ended")
            c["reserved"] = 0
        hosp = users[c["hospital"]]
        need = c["count"] - received - len(sent) - c["reserved"]
        banks = {
            u["id"]: distance(s, hosp, u)
            for u in users.values()
            if u["role"] == "bank"
            and u["verified"]
            and u["active"]
            and u["id"] not in c["declined"]
        }
        banks = {i: d for i, d in banks.items() if d <= radii[-1]}
        stock = [
            b
            for b in units
            if b["bank"] in banks
            and b["group"] == c["group"]
            and b["component"] == c["component"]
            and b["status"] == "Available"
            and now() - b["confirmed"] < stale
        ]
        if c.get("nearby") != len(stock):
            event(s, "system", "Supply changed", cid)
        c.update(nearby=len(stock), needed=need, banks=sorted(banks, key=banks.get))
        invitations = [a for a in alerts if a["case"] == cid]
        recruit = active and need > len(stock) and banks
        for a in invitations:
            donor = users[a["donor"]]
            if a["status"] == "Invited" and (
                not recruit
                or not donor["available"]
                or not donor["consent"]
                or not donor["active"]
                or donor["group"] != c["group"]
                or a["bank"] not in banks
                or distance(s, donor, hosp) > a["radius"]
            ):
                a["status"] = "Stopped"
                event(s, "system", "Alert stopped", a["id"])
            if a["status"] in ("Accepted", "Screened") and (
                not active
                or not need
                or a["bank"] not in banks
                or not donor["consent"]
                or not donor["active"]
                or donor["group"] != c["group"]
            ):
                a["status"] = "Stopped"
                event(s, "system", "Appointment stopped", a["id"])
        if not active:
            continue
        accepted = sum(
            a["status"] in ("Accepted", "Collected", "Screened", "Tested", "Processed")
            for a in invitations
        )
        if received:
            status = "Partially Fulfilled"
        elif not need:
            status = "Blood Released" if sent else "Blood Reserved"
        elif len(stock) >= need:
            status = "Reservation Pending"
        elif accepted:
            status = "Donor Accepted"
        else:
            status = "Searching Donors"
        if recruit:
            if not c.get("search"):
                c["search"] = now()
            level = min(len(radii) - 1, (now() - c["search"]) // interval)
            radius = radii[level]
            if c.get("radius") != radius:
                event(s, "system", f"Search {radius} km", cid)
            c["radius"] = radius
            if level == len(radii) - 1 and not accepted:
                status = "Escalated"
            candidates = []
            for u in users.values():
                if (
                    u["role"] != "donor"
                    or not u["active"]
                    or not u["consent"]
                    or not u["available"]
                    or u["group"] != c["group"]
                ):
                    continue
                history = [a for a in alerts if a["donor"] == u["id"]]
                if (
                    any(
                        a["case"] == cid or a["status"] in ("Accepted", "Screened")
                        for a in history
                    )
                    or sum(a["created"] > now() - 86400 for a in history) >= u["limit"]
                ):
                    continue
                d = distance(s, u, hosp)
                if d <= radius:
                    candidates.append((d, u["id"]))
            slots = max(0, need - len(stock) - accepted)
            outstanding = [a for a in invitations if a["status"] == "Invited"]
            for a in outstanding[slots:]:
                a["status"] = "Stopped"
            for _, uid in sorted(candidates)[: max(0, slots - len(outstanding))]:
                bank = min(banks, key=lambda i: distance(s, users[uid], users[i]))
                a = add(
                    s,
                    Alert,
                    case=cid,
                    donor=uid,
                    bank=bank,
                    status="Invited",
                    radius=radius,
                )
                alerts.append(a)
                event(s, "system", "Invited", a["id"])
        elif need and not banks:
            status = "Escalated"
        change(s, c, status)


def tick():
    with transaction() as s:
        reconcile(s)


@asynccontextmanager
async def lifespan(app):
    init()

    async def worker():
        while True:
            try:
                await asyncio.to_thread(tick)
            except (RuntimeError, ValueError, SQLAlchemyError, KeyError, TypeError):
                import logging

                logging.getLogger(__name__).error(
                    "Unable to refresh inventory, retrying in five seconds"
                )
            await asyncio.sleep(5)

    task = asyncio.create_task(worker())
    yield
    task.cancel()


app = FastAPI(title="LifeLink", lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"detail": "Check the submitted fields"}, 422)


limits = defaultdict(deque)


@app.middleware("http")
async def limit(req: Request, call_next):
    if int(req.headers.get("content-length") or 0) > 250000:
        return JSONResponse({"detail": "Request too large"}, 413)
    q = limits[req.client.host, req.url.path.startswith("/api/auth")]
    while q and q[0] < time.time() - 60:
        q.popleft()
    if len(q) >= (30 if req.url.path.startswith("/api/auth") else 300):
        return JSONResponse({"detail": "Slow down"}, 429)
    q.append(time.time())
    response = await call_next(req)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.post("/api/auth/{action}")
def account(action: str, f: Form):
    with transaction() as s:
        if action == "register":
            u = register(s, f)
            if not u["verified"]:
                return {"pending": True}
        elif action == "login":
            u = lookup(s, f.email)
            try:
                check(
                    u and u["active"] and hashpw.verify(u["password"], f.password),
                    "Invalid login",
                    401,
                )
            except VerifyMismatchError:
                raise HTTPException(401, "Invalid login")
            check(u["verified"], "Awaiting administrator verification")
        elif action == "refresh":
            u = auth(s, f.refresh, "refresh")
        else:
            raise HTTPException(404)
        return tokens(u)


def execute(s, u, action, f):
    role = u["role"]
    uid = u["id"]
    if action == "inviteStaff" and role in ("bank", "hospital") and not u.get("org"):
        valid(f.name.strip() and "@" in f.email and len(f.password) >= 12)
        check(not lookup(s, f.email), "Account unavailable", 409)
        member = add(
            s,
            User,
            org=uid,
            role="staff",
            email=f.email.strip().lower(),
            password=hashpw.hash(f.password),
            name=f.name,
            verified=True,
            active=True,
            session="",
        )
        return member["id"]
    if action == "removeStaff" and role in ("bank", "hospital") and not u.get("org"):
        member = find(s, User, f.id)
        check(member.get("org") == uid)
        member.update(active=False, session="", email="", password="")
        return f.id
    if action == "changePassword":
        try:
            check(hashpw.verify(u["password"], f.password))
        except VerifyMismatchError:
            raise HTTPException(403, "Incorrect password")
        valid(len(f.newPassword) >= 10)
        u.update(password=hashpw.hash(f.newPassword), session="")
    elif action == "logout":
        u["session"] = ""
    elif action == "delete":
        check(role in ("patient", "donor"))
        check(
            not any(
                c["owner"] == uid and c["status"] not in closed for c in rows(s, Case)
            ),
            "Close active requests first",
            409,
        )
        u.update(
            active=False,
            name="Deleted",
            email="",
            password="",
            session="",
            consent=False,
            point=None,
            available=False,
        )
        for c in rows(s, Case):
            if c["owner"] == uid:
                c["ref"] = seal("Deleted")
    elif role == "admin" and action in ("approve", "suspend", "restore"):
        target = find(s, User, f.id)
        check(target["role"] != "admin" and target["email"])
        if action == "approve":
            target["verified"] = True
        else:
            target.update(active=action == "restore", session="")
    elif action == "preferences" and role == "donor":
        u.update(f.preferences())
        u["topic"] = (
            (u.get("topic") or seal("ll-" + secrets.token_hex(24)))
            if u["push"]
            else None
        )
    elif action == "request" and role in ("hospital", "patient"):
        h = find(s, User, uid if role == "hospital" else f.hospital)
        valid(h["role"] == "hospital" and h["verified"] and h["active"])
        f.blood()
        valid(
            f.ref.strip() and now() < f.due < now() + 31536000,
            "Use a confidential reference and future deadline",
        )
        return add(
            s,
            Case,
            owner=uid,
            hospital=h["id"],
            ref=seal(f.ref),
            group=f.group,
            component=f.component,
            count=f.count,
            due=f.due,
            status="Submitted",
            priority="Unassigned",
            declined=[],
        )["id"]
    elif action in ("verify", "reject", "cancel", "declineStock", "reserve"):
        c = find(s, Case, f.id)
        check(c["status"] not in closed, "Request already closed", 409)
        if action == "cancel":
            check(uid in (c["hospital"], c["owner"]) and not c["issued"])
            change(s, c, "Cancelled")
        elif action in ("verify", "reject"):
            check(uid == c["hospital"] and c["status"] == "Submitted")
            if action == "verify":
                valid(f.priority in ("Emergency", "Urgent", "Routine"))
                c["priority"] = f.priority
                change(s, c, "Verified")
            else:
                change(s, c, "Rejected")
        else:
            check(role == "bank" and uid in c["banks"] and c["status"] != "Submitted")
            check(c["needed"] > 0, "Already covered", 409)
            if action == "declineStock":
                c["declined"] = c["declined"] + [uid]
            else:
                b = find(s, Unit, f.unit)
                check(b["bank"] == uid)
                check(
                    b["status"] == "Available"
                    and b["expires"] > now()
                    and now() - b["confirmed"] < stale
                    and all(b[k] == c[k] for k in ("group", "component")),
                    "Unit unavailable",
                    409,
                )
                b.update(
                    status="Reserved",
                    case=f.id,
                    until=min(now() + hold, c["due"], b["expires"]),
                )
                event(s, uid, "Reserved for " + f.id, b["id"])
    elif action in ("stock", "collect") and role == "bank":
        f.blood()
        valid(
            0 < f.collected <= now() < f.expires and f.code.strip(),
            "Check label and dates",
        )
        check(
            not any(
                b["code"] == f.code.strip() and b["bank"] == uid for b in rows(s, Unit)
            ),
            "Duplicate label",
            409,
        )
        if action == "collect":
            a = find(s, Alert, f.id)
            check(a["bank"] == uid and a["status"] == "Screened")
            c = find(s, Case, a["case"])
            valid(c["group"] == f.group and c["component"] == f.component)
            a["status"] = "Collected"
        b = add(
            s,
            Unit,
            code=f.code.strip(),
            group=f.group,
            component=f.component,
            collected=f.collected,
            expires=f.expires,
            confirmed=now(),
            status="Quarantined" if action == "collect" else "Available",
            bank=uid,
            case="",
            until=0,
            source=f.id if action == "collect" else "",
        )
        if action == "collect":
            a["unit"] = b["id"]
        return b["id"]
    elif action in ("confirm", "quarantine", "unreserve", "issue", "receive"):
        b = find(s, Unit, f.id)
        if action == "receive":
            check(
                b["status"] == "Issued" and find(s, Case, b["case"])["hospital"] == uid
            )
            b["status"] = "Received"
        else:
            check(uid == b["bank"])
            if action == "confirm":
                check(b["status"] == "Available")
                b.update(confirmed=now(), warned=False)
            elif action == "quarantine":
                check(b["status"] in ("Available", "Reserved"))
                b.update(status="Quarantined", case="", until=0)
            else:
                check(
                    b["status"] == "Reserved"
                    and b["until"] > now()
                    and b["expires"] > now()
                )
                if action == "unreserve":
                    release(s, b, "Reservation cancelled")
                else:
                    b["status"] = "Issued"
    elif action in (
        "accept",
        "decline",
        "screen",
        "test",
        "process",
        "clear",
        "fail",
        "withdraw",
    ):
        a = find(s, Alert, f.id)
        if action in ("accept", "decline", "withdraw"):
            check(
                uid == a["donor"]
                and a["status"] == ("Accepted" if action == "withdraw" else "Invited")
            )
            if action == "accept":
                valid(
                    now() < f.due < find(s, Case, a["case"])["due"],
                    "Choose a future visit before the deadline",
                )
                a.update(status="Accepted", appointment=f.due)
                u["available"] = False
            else:
                a["status"] = "Declined"
        else:
            check(uid == a["bank"])
            transitions = {
                "screen": ("Accepted", "Screened"),
                "test": ("Collected", "Tested"),
                "process": ("Tested", "Processed"),
                "clear": ("Processed", "Cleared"),
            }
            if action == "fail":
                check(
                    a["status"]
                    in ("Accepted", "Screened", "Collected", "Tested", "Processed")
                )
                a["status"] = "Deferred"
            else:
                before, after = transitions[action]
                check(a["status"] == before)
                if action == "screen":
                    check(find(s, User, a["donor"])["consent"])
                if action == "clear":
                    b = find(s, Unit, a["unit"])
                    check(b["status"] == "Quarantined" and b["expires"] > now())
                    b.update(status="Available", confirmed=now())
                    event(s, uid, "Cleared", b["id"])
                a["status"] = after
    else:
        raise HTTPException(403, "Action unavailable")
    return (
        uid if action in ("preferences", "logout", "delete", "changePassword") else f.id
    )


def plan(uid, f):
    f.blood()
    with transaction(False) as s:
        u = find(s, User, uid)
        check(u["role"] == "bank" and u["active"] and u["verified"])
        stock = [
            b["expires"]
            for b in rows(s, Unit)
            if b["bank"] == uid
            and b["group"] == f.group
            and b["component"] == f.component
            and b["status"] == "Available"
            and b["expires"] > now()
            and now() - b["confirmed"] < stale
        ]
    try:
        result = evaluate(f.csv, uid + f.group + f.component, len(stock), stock)
    except (ValueError, TypeError, OverflowError):
        raise HTTPException(
            422,
            "Use consecutive daily records ending within 30 days and non-negative integer counts",
        )
    with transaction() as s:
        rid = add(
            s,
            Report,
            bank=uid,
            group=f.group,
            component=f.component,
            result=result,
            history=seal(f.csv),
        )["id"]
        event(s, uid, "forecast", rid)
        return rid


@app.post("/api/actions/{action}")
def mutate(action: str, f: Form, token: Annotated[str, Depends(bearer)]):
    if action == "forecast":
        with transaction(False) as s:
            uid = principal(s, auth(s, token))["id"]
        return {"id": plan(uid, f)}
    with transaction() as s:
        u = auth(s, token)
        reconcile(s)
        target = execute(
            s,
            u
            if action
            in ("changePassword", "logout", "inviteStaff", "removeStaff", "delete")
            else principal(s, u),
            action,
            f,
        )
        event(s, u["id"], action, target)
        reconcile(s)
        return {"id": target}


@app.get("/api/dashboard")
def dashboard(token: Annotated[str, Depends(bearer)]):
    with transaction(False) as s:
        account = auth(s, token)
        u = principal(s, account)
        role = u["role"]
        uid = u["id"]
        users = rows(s, User)
        orgs = [
            public(x)
            for x in users
            if x["role"] in ("hospital", "bank") and x["active"] and x["verified"]
        ]
        banks = {o["id"] for o in orgs if o["role"] == "bank"}
        cases = []
        received = set()
        allcases = rows(s, Case)
        for c in allcases:
            if uid == c["hospital"]:
                received.add(c["id"])
            if (
                uid in (c["owner"], c["hospital"])
                or (uid in c["banks"] and c["status"] != "Submitted")
                or role == "admin"
            ):
                item = {
                    k: v for k, v in c.items() if k not in ("owner", "ref", "declined")
                }
                if uid in (c["owner"], c["hospital"]):
                    item["ref"] = read(c["ref"])
                cases.append(item)
        stock = {}
        units = []
        for b in rows(s, Unit):
            if b["bank"] == uid or (
                b["case"] in received
                and b["status"] in ("Reserved", "Issued", "Received")
            ):
                units.append({k: v for k, v in b.items() if k != "source"})
            if (
                b["bank"] in banks
                and b["status"] == "Available"
                and b["expires"] > now()
            ):
                k = (b["bank"], b["group"], b["component"])
                row = stock.setdefault(
                    k,
                    {
                        "bank": k[0],
                        "group": k[1],
                        "component": k[2],
                        "quantity": 0,
                        "stale": 0,
                        "confirmed": 0,
                    },
                )
                row["confirmed"] = max(row["confirmed"], b["confirmed"])
                row["stale" if now() - b["confirmed"] >= stale else "quantity"] += 1
        alerts = []
        for a in rows(s, Alert):
            if uid in (a["bank"], a["donor"]):
                c = next(x for x in allcases if x["id"] == a["case"])
                alerts.append(
                    dict(
                        **{k: v for k, v in a.items() if k not in ("donor", "case")},
                        group=c["group"],
                        component=c["component"],
                        due=c["due"],
                    )
                )
        me = public(u)
        if account.get("org"):
            me["name"] = account["name"] + " · " + u["name"]
        elif role in ("hospital", "bank"):
            me["staff"] = [
                public(x) for x in users if x.get("org") == uid and x["active"]
            ]
        if role == "donor":
            me.update({k: u[k] for k in ("group", "available", "consent", "limit")})
            if u.get("topic"):
                me["topic"] = read(u["topic"])
            if u["point"]:
                me["lat"], me["lon"] = location(u)
        accounts = (
            [
                dict(
                    **public(x),
                    document=read(x["document"]) if x.get("document") else "",
                )
                for x in users
            ]
            if role == "admin"
            else []
        )
        relevant = {i["id"] for i in cases + units + alerts}
        events = [
            e
            for e in rows(s, Event)
            if role == "admin"
            or e["actor"] == uid
            or (role in ("bank", "hospital") and e["target"] in relevant)
        ]
        return {
            "me": me,
            "orgs": orgs,
            "stock": list(stock.values()),
            "units": units,
            "cases": cases,
            "alerts": alerts,
            "accounts": accounts,
            "events": sorted(events, key=lambda e: e["created"], reverse=True),
            "reports": [
                {k: v for k, v in r.items() if k != "history"}
                for r in rows(s, Report)
                if r["bank"] == uid
            ],
        }


def revision(token):
    with transaction(False) as s:
        auth(s, token)
        return s.scalar(text("SELECT COUNT(*) FROM events"))


@app.websocket("/ws")
async def updates(ws: WebSocket):
    await ws.accept()
    try:
        token = await asyncio.wait_for(ws.receive_text(), 5)
        last = None
        while True:
            value = await asyncio.to_thread(revision, token)
            if value != last:
                await ws.send_text("refresh")
            last = value
            try:
                await asyncio.wait_for(ws.receive_text(), 1)
            except TimeoutError:
                pass
    except (
        RuntimeError,
        HTTPException,
        WebSocketDisconnect,
        TimeoutError,
        SQLAlchemyError,
    ):
        try:
            await ws.close()
        except RuntimeError:
            pass


if __name__ == "__main__":
    init()
    with transaction() as s:
        register(
            s,
            Form(
                role="admin",
                name="Administrator",
                email=input("Administrator email: "),
                password=getpass.getpass("Password (10+ characters): "),
            ),
            True,
        )
