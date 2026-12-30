"""Run against the disposable browser test API only."""

import os, secrets
from playwright.sync_api import sync_playwright
from backend.main import *

assert os.environ["DATABASE_URL"].startswith("sqlite:////tmp/")
init()
pwd = secrets.token_hex(12)
with transaction() as s:
    for role in ["patient", "donor", "hospital", "bank", "admin"]:
        u = register(
            s,
            Form(
                name=role,
                email=pwd + "@" + role + ".test",
                role=role,
                password=pwd,
                group="A+",
                city="Test",
                document="Test",
                phone="test",
                lat=12,
                lon=77,
            ),
            role == "admin",
        )
        u["verified"] = True
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    for role in ["patient", "donor", "hospital", "bank", "admin"]:
        page = b.new_page(
            viewport={"width": 390 if role == "donor" else 1320, "height": 850}
        )
        page.set_default_timeout(12000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("https://tile.openstreetmap.org/**", lambda route: route.abort())
        page.goto("http://localhost:5175")
        page.locator("[name=email]").fill(pwd + "@" + role + ".test")
        page.locator("[name=password]").fill(pwd)
        page.locator("form>button").click()
        page.get_by_text("● Connected").first.wait_for()
        for link in page.locator("nav a").all():
            label = link.inner_text()
            link.click()
            page.get_by_role("heading", name=label, exact=True).first.wait_for()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                label
            )
        assert not errors, errors
        print(role, "OK", flush=True)
        page.close()
    b.close()
