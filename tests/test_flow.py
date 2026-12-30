import os, secrets, time, tempfile
from concurrent.futures import ThreadPoolExecutor

os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_URL", "sqlite:///" + tempfile.mktemp(suffix=".db")
)
os.environ["LIFELINK_KEY"] = secrets.token_hex(32)
from backend.main import *
from fastapi.testclient import TestClient
from datetime import date, timedelta

init()
client = TestClient(app)
blood = dict(group="O+", component="Plasma")
t = now()


def post(route, fields={}, token="", status=200):
    r = client.post(
        "/api/" + route, json=fields, headers={"Authorization": "Bearer " + token}
    )
    assert r.status_code == status, r.text
    return r.json()


def act(token, action, id="", status=200, **kw):
    return post("actions/" + action, dict(id=id, **kw), token, status)[
        "id" if status == 200 else "detail"
    ]


def view(token):
    return client.get(
        "/api/dashboard", headers={"Authorization": "Bearer " + token}
    ).json()


def test_care_chain():
    seed = secrets.token_hex(6)
    with transaction() as s:
        admin = tokens(
            register(
                s,
                Form(role="admin", email=seed + "@admin", name="admin", password=seed),
                True,
            )
        )["access"]

    def signup(role, name):
        login = dict(email=name + "@" + seed, password=seed)
        r = post(
            "auth/register",
            dict(
                **login,
                role=role,
                name=name + seed,
                document="test",
                phone="test",
                city="Test",
                lat=12,
                lon=79,
                consent=True,
                available=True,
                group="O+",
            ),
        )
        if r.get("pending"):
            post("auth/login", login, status=403)
            act(
                admin,
                "approve",
                next(
                    x["id"] for x in view(admin)["accounts"] if x["name"] == name + seed
                ),
            )
            r = post("auth/login", login)
        return r["access"]

    donor = signup("donor", "donor")
    hospital = signup("hospital", "hospital")
    bank = signup("bank", "bank")
    patient = signup("patient", "patient")
    other = signup("hospital", "other")
    h = view(hospital)["me"]["id"]

    def stock(code):
        return dict(code=code, **blood, collected=t - 300, expires=t + 5000)

    unit = act(bank, "stock", **stock("first"))
    act(patient, "stock", status=403, **stock("bad"))

    def request():
        return act(
            patient,
            "request",
            **blood,
            ref="confidential",
            count=2,
            due=t + 7200,
            hospital=h,
        )

    case = request()
    assert not view(other)["cases"]
    act(other, "verify", case, 403, priority="Urgent")
    with client.websocket_connect("/ws") as ws:
        ws.send_text(patient)
        assert ws.receive_text() == "refresh"
        act(hospital, "verify", case, priority="Urgent")
        assert ws.receive_text() == "refresh"
    assert "confidential" not in str(view(bank))

    def reserve(_):
        return client.post(
            "/api/actions/reserve",
            headers={"Authorization": "Bearer " + bank},
            json=dict(id=case, unit=unit),
        ).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(reserve, range(2))) == [200, 409]
    a = view(donor)["alerts"][0]["id"]
    act(donor, "accept", a, due=t + 600)
    act(bank, "screen", a)
    second = act(bank, "collect", a, **stock("second"))
    act(bank, "reserve", case, 409, unit=second)
    act(bank, "clear", a, 403)
    for step in ["test", "process", "clear"]:
        act(bank, step, a)
    act(bank, "reserve", case, unit=second)
    for i in (unit, second):
        act(bank, "issue", i)
        act(other, "receive", i, 403)
        act(hospital, "receive", i)
    assert view(patient)["cases"][0]["status"] == "Fulfilled"
    assert not view(patient)["alerts"]
    act(donor, "preferences", group="O+", consent=False)
    unit = act(bank, "stock", **stock("third"))
    new = request()
    act(hospital, "verify", new, priority="Routine")
    act(bank, "reserve", new, unit=unit)
    assert len(view(donor)["alerts"]) == 1
    act(patient, "cancel", new)
    assert any(b["quantity"] == 1 for b in view(patient)["stock"])
    act(bank, "forecast", **blood, csv="bad", status=422)
    act(bank, "forecast", **blood, csv=series(125))
    assert len(view(bank)["reports"][0]["result"]["future"]) == 30


def series(n):
    return "date,demand,inventory,shortage,expiring\n" + "".join(
        f"{date.today() - timedelta(days=i)},{i % 7},10,0,1\n" for i in range(n, 0, -1)
    )


def test_insufficient():
    assert (
        evaluate(series(10), "example", 0, [])["message"]
        == "Insufficient Historical Data."
    )


def test_rotation():
    user = secrets.token_hex(10)
    r = post(
        "auth/register",
        dict(email=user + "@test", password=user, name=user, role="patient"),
    )
    post("auth/refresh", dict(refresh=r["refresh"]))
    post("auth/refresh", dict(refresh=r["refresh"]), status=401)
    assert client.get("/api/dashboard").status_code == 401


def test_inventory_timeouts():
    with transaction() as s:
        # Isolated synthetic labels, no live stock.
        for label, expiry, until in [("expired", -10, 100), ("returned", 1000, -5)]:
            add(
                s,
                Unit,
                bank="synthetic",
                code=label,
                status="Reserved",
                case="fixture",
                until=now() + until,
                expires=now() + expiry,
                confirmed=now(),
                **blood,
            )
        reconcile(s)
        records = {b["code"]: b for b in rows(s, Unit)}
        assert records["expired"]["status"] == "Expired"
        assert records["returned"]["status"] == "Available"
        assert not records["returned"]["case"]


def test_radius_and_push(monkeypatch):
    from backend import jobs

    with transaction() as s:

        def make(role, lat):
            u = register(
                s,
                Form(
                    email=secrets.token_hex(5) + "@test",
                    password=secrets.token_hex(10),
                    name="fixture",
                    role=role,
                    lat=lat,
                    lon=1,
                    group="AB-",
                    available=True,
                    consent=True,
                    push=True,
                    city="test",
                    phone="test",
                    document="test",
                ),
            )
            u["verified"] = True
            return u["id"]

        h = make("hospital", 1)
        bank = make("bank", 1)
        donor = make("donor", 1.07)
        c = add(
            s,
            Case,
            hospital=h,
            owner=h,
            group="AB-",
            component="Plasma",
            due=now() + 3600,
            count=1,
            status="Verified",
            declined=[],
            ref=seal("test"),
        )
        reconcile(s)
        assert not [a for a in rows(s, Alert) if a["donor"] == donor]
        c["search"] = now() - interval
        reconcile(s)
        reconcile(s)
        alerts = [a for a in rows(s, Alert) if a["donor"] == donor]
        assert len(alerts) == 1 and alerts[0]["radius"] == 10
        aid = alerts[0]["id"]
    monkeypatch.setenv("NTFY_URL", "https://fixture.invalid")
    monkeypatch.setenv("NTFY_TOKEN", "test-only")

    def failed(*args, **kwargs):
        raise jobs.httpx.ConnectError("simulated")

    monkeypatch.setattr(jobs.httpx, "post", failed)
    jobs.push()
    with transaction() as s:
        a = find(s, Alert, aid)
        assert a["delivery"] == "Failed"
        execute(s, find(s, User, donor), "decline", Form(id=aid))
        assert a["status"] == "Declined"


def test_invalid_credentials():
    post(
        "auth/login",
        dict(email="unknown@example.invalid", password="incorrect"),
        status=401,
    )
    post(
        "auth/register",
        dict(role="admin", name="no", email="no@test", password="cannotregister"),
        status=422,
    )


def test_staff():
    password = secrets.token_hex(10)
    with transaction() as s:
        org = register(
            s,
            Form(
                email=password + "@hospital",
                password=password,
                name="Hospital",
                role="hospital",
                city="District",
                document="1",
                lat=3,
                lon=4,
                phone="test",
            ),
        )
        org["verified"] = True
        manager = tokens(org)["access"]
    login = dict(email=password + "@employee", password=password)
    mid = act(manager, "inviteStaff", name="Member", **login)
    member = post("auth/login", login)["access"]
    assert (
        view(member)["me"]["role"] == "hospital" and "staff" not in view(member)["me"]
    )
    act(member, "inviteStaff", status=403, name="nested", **login)
    act(manager, "removeStaff", mid)
    assert (
        client.get(
            "/api/dashboard", headers={"Authorization": "Bearer " + member}
        ).status_code
        == 401
    )
