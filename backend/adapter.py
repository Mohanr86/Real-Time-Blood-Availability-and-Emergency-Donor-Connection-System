"""Authenticated import of an authorized partner's CSV export. Never scrape a portal."""

import csv
import getpass
import os
import sys
from datetime import datetime

import httpx

from .main import Form


def convert(row):
    def epoch(key):
        value = datetime.fromisoformat(row[key])
        if not value.tzinfo:
            raise ValueError("Timezone required")
        return int(value.timestamp())

    if row["status"] != "Cleared":
        raise ValueError("Only cleared stock can be imported")
    f = Form(
        code=row["label"],
        group=row["group"],
        component=row["component"],
        collected=epoch("collected"),
        expires=epoch("expires"),
    )
    f.blood()
    return f.model_dump(include={"code", "component", "group", "expires", "collected"})


if __name__ == "__main__":
    origin = os.environ.get("LIFELINK_ORIGIN", "http://127.0.0.1:8000")
    if not (origin.startswith("https://") or origin == "http://127.0.0.1:8000"):
        raise ValueError("HTTPS required")
    with open(sys.argv[1], encoding="utf-8-sig") as file:
        batch = [convert(row) for row in csv.DictReader(file)]
    if input(f"Confirm {len(batch)} professionally cleared units (yes): ") != "yes":
        raise SystemExit(1)
    with httpx.Client(base_url=origin) as api:
        res = api.post(
            "/api/auth/login",
            json={"email": input("Bank email: "), "password": getpass.getpass()},
        )
        api.headers["Authorization"] = (
            "Bearer " + res.raise_for_status().json()["access"]
        )
        for n, row in enumerate(batch, 1):
            api.post("/api/actions/stock", json=row).raise_for_status()
            print("Recorded row", n)
        api.post("/api/actions/logout", json={}).raise_for_status()
