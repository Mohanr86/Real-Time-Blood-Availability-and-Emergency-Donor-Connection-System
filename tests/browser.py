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
            viewport={"width": 390, "height": 850}
        )
        page.set_default_timeout(30000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("https://tile.openstreetmap.org/**", lambda route: route.abort())
        page.goto("http://localhost:5175")
        page.locator("[name=email]").fill(pwd + "@" + role + ".test")
        page.locator("[name=password]").fill(pwd)
        page.locator("form.sign>button").click()
        page.get_by_text("● Connected").first.wait_for()
        def fits():
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), role

        def visit(link):
            name = link.get_attribute("href").split("/")[-1].replace("%20", " ")
            link.click()
            page.locator(".content header h2").get_by_text(name, exact=True).wait_for()
            fits()

        for width in [320, 390]:
            page.set_viewport_size({"width": width, "height": 800})
            fits()
            for link in page.locator(".dock a").all():
                visit(link)
            more = page.locator(".dock button")
            more.click()
            extras = page.locator(".sheet[open]>a").all()
            page.keyboard.press("Escape")
            for i in range(len(extras)):
                more.click()
                visit(page.locator(".sheet[open]>a").nth(i))
        page.set_viewport_size({"width":1320, "height":850})
        for link in page.locator("aside nav a").all():
            visit(link)
        assert not errors, errors
        print(role, "OK", flush=True)
        page.close()
    b.close()
