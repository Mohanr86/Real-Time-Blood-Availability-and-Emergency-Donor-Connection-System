"""Run only against a disposable local demo container. No credentials required."""

import sys
import time

import httpx
from playwright.sync_api import sync_playwright

base = "http://127.0.0.1:" + str(int(sys.argv[1]))
one = httpx.Client(base_url=base, timeout=45)
two = httpx.Client(base_url=base, timeout=45)


def enter(role, client=one):
    r = client.post("/api/demo", json={"role": role}).raise_for_status()
    client.headers["Authorization"] = "Bearer " + r.json()["access"]
    state = dashboard(client)
    assert state["me"]["role"] == role
    return state


def dashboard(client=one):
    return client.get("/api/dashboard").raise_for_status().json()


def act(action, **data):
    r = one.post("/api/actions/" + action, json=data)
    assert r.status_code == 200, (action, r.status_code, r.text)
    return r.json()["id"]


assert one.get("/healthz").json() == {"status": "ok"}
assert one.get("/api/dashboard").status_code == 401
assert one.post("/api/auth/register", json={}).status_code == 403
case = enter("patient")["cases"][0]["id"]
assert case != enter("patient", two)["cases"][0]["id"]
assert two.get(
    "/api/dashboard", headers={"Authorization": one.headers["Authorization"]}
).status_code in (401, 404)
enter("hospital")
act("verify", id=case, priority="Emergency")
first = enter("bank")["units"][0]["id"]
act("reserve", id=case, unit=first)
visit = enter("donor")["alerts"][0]["id"]
now = int(time.time())
act("accept", id=visit, due=now + 1200)
enter("bank")
act("screen", id=visit)
second = act(
    "collect",
    id=visit,
    code="DEMO-02",
    group="O+",
    component="Plasma",
    collected=now - 60,
    expires=now + 100000,
)
for step in ["test", "process", "clear"]:
    act(step, id=visit)
act("reserve", id=case, unit=second)
for uid in [first, second]:
    act("issue", id=uid)
act("forecast", group="O+", component="Plasma")
assert len(dashboard()["reports"][0]["result"]["future"]) == 30
enter("hospital")
act("receive", id=first)
assert dashboard()["cases"][0]["status"] == "Partially Fulfilled"
act("receive", id=second)
assert enter("admin")["cases"][0]["status"] == "Fulfilled"
assert dashboard(two)["cases"][0]["status"] == "Submitted"
print("Isolation, request to receipt and forecast passed", flush=True)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    page = b.new_page(
        viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
    )
    page.set_default_timeout(45000)
    page.goto(base)
    page.locator(".chooser").wait_for()
    assert page.locator(".chooser>button").count() == 5
    for i in range(5):
        page.locator(".chooser>button").nth(i).click()
        page.get_by_text("● Connected").wait_for()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        page.locator(".quick .primary").click()
        page.locator(".demoSwitch").click()
        page.locator(".chooser").wait_for()
    print("All five phone dashboards and role switching passed", flush=True)
    b.close()
