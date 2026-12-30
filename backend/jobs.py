"""Optional Redis-backed notifications and scheduled planning. Never send identifiers."""

import os

import httpx
from celery import Celery
from fastapi import HTTPException

from .main import (
    Alert,
    Case,
    Form,
    Report,
    User,
    event,
    find,
    now,
    plan,
    read,
    rows,
    transaction,
)

app = Celery("lifelink", broker=os.getenv("BROKER", "redis://localhost:6379/0"))
app.conf.beat_schedule = {
    "invitations": {"task": "push", "schedule": 15.0},
    "planning": {"task": "retrain", "schedule": 86400.0},
}


@app.task(name="push")
def push():
    endpoint = os.getenv("NTFY_URL", "")
    token = os.getenv("NTFY_TOKEN", "")
    if not endpoint.startswith("https://") or not token:
        return
    with transaction(False) as s:
        ids = [
            a["id"]
            for a in rows(s, Alert)
            if a["status"] == "Invited" and not a.get("delivery")
        ]
    for aid in ids:
        with transaction() as s:
            a = find(s, Alert, aid)
            donor = find(s, User, a["donor"])
            if (
                a["status"] != "Invited"
                or a.get("delivery")
                or not donor["active"]
                or not donor["consent"]
                or not donor["available"]
                or not donor.get("topic")
                or find(s, Case, a["case"])["due"] <= now()
            ):
                continue
            url = endpoint.rstrip("/") + "/" + read(donor["topic"])
            a["delivery"] = "Queued"
            event(s, "worker", "Queued", aid)
        try:
            httpx.post(
                url,
                headers={"Authorization": "Bearer " + token},
                content="Check LifeLink for an invitation.",
                timeout=4,
            ).raise_for_status()
            result = "Published"
        except httpx.HTTPError:
            result = "Failed"
        with transaction() as s:
            find(s, Alert, aid)["delivery"] = result
            event(s, "worker", result, aid)


@app.task(name="retrain")
def retrain():
    with transaction(False) as s:
        latest = {}
        for r in sorted(rows(s, Report), key=lambda x: x["created"]):
            if r.get("history"):
                latest[r["bank"], r["component"], r["group"]] = r
    for (bank, component, group), r in latest.items():
        if now() - r["created"] < 82800:
            continue
        try:
            plan(bank, Form(group=group, component=component, csv=read(r["history"])))
        except (ValueError, RuntimeError, OSError, HTTPException):
            with transaction() as s:
                event(s, "worker", "Retraining failed", bank)
