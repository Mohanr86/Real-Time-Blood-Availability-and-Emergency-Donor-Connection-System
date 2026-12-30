# LifeLink

[Deploy the five-role demo on Render Free](https://render.com/deploy?repo=https://github.com/Mohanr86/Real-Time-Blood-Availability-and-Emergency-Donor-Connection-System) · [Deployment instructions](docs/render.md)

[Phone installation and sharing](docs/mobile.md) · [Offline interactive simulation](demo/tour.html)

An academic application for coordinating blood requests and tracking staff-confirmed stock. No patient names are required. No stock, institution, donor or emergency is seeded. Use fictitious data in an isolated demonstration. Contact emergency services and the hospital directly in an emergency. This software has no clinical validation.

## Run locally

Use a Unix shell with Docker Compose v2, OpenSSL, Python 3.12 and Node 24. From the repository root, generate new secrets **only on first installation**. The supplied workspace already has a private .env. Preserve it with your database. Losing the key makes encrypted fields unreadable.

```sh
if [ ! -e .env ]; then
  (umask 077; printf 'LIFELINK_KEY=%s\nPOSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 32)" "$(openssl rand -hex 24)" >.env)
fi
docker compose up -d --wait db
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
./run.sh -m backend.main
./run.sh -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

The interactive backend.main command creates a local administrator. Enter a unique email and strong password, no default credentials exist. In another terminal run `npm --prefix frontend run dev -- --port 5174 --strictPort`. The web address is http://localhost:5174 and interactive OpenAPI is at http://127.0.0.1:8000/docs. Use the same web origin for API and WebSocket traffic. Refreshing the browser clears its in-memory session. The Android client can restore its own session. One login per account is active at a time.

### Container deployment

Run `docker compose up -d --build` instead of starting the development servers. Run `docker compose exec api python -m backend.main` to create the administrator if necessary. Nginx serves http://127.0.0.1:8080. On this managed cloud machine use `docker compose -f compose.yaml -f compose.cloud.yaml up -d --build` to mount the host CA bundle during package installation. Use a trusted TLS reverse proxy with WebSocket upgrade support before any external access. Keep the database and Redis private. Use one Celery scheduler. Database initialization runs on a new volume. For existing installations apply the idempotent SQL via `docker compose exec -T db psql -U postgres -v ON_ERROR_STOP=1 < migrations/001_initial.sql`.

Create a restricted dump with `./backup.sh`. Store encrypted backups and the key separately. Restore into a **new** database with `docker compose exec -T db createdb -U postgres recovered` and `docker compose exec -T db pg_restore -U postgres -e -d recovered < backups/FILE.dump`. Verify counts, decryption and login in isolation before switching to a restored database. Database dumps exclude serialized models. Retrain from authorized history. Do not load untrusted Joblib files.

### Demonstration guide

1. Register the hospital and bank with organizational contact details, approved coordinates and a document reference. Check evidence independently before using Accounts → Verify institution. Managers add or revoke individual staff under Settings. Deliver the initial password privately and change it at first use.
2. Register a donor. Opt into location, alerts and availability. A donor can withdraw permission by clearing consent in Settings and saving. Use separate browser profiles or tabs for separate roles.
3. Bank → Inventory records a unique label, group, component, collection and expiry for **already cleared** stock. Use Appointments for new collections. Blood search shows aggregated fresh stock and stale counts. Map tiles need access to tile.openstreetmap.org. Sorting by distance uses the searcher's coordinates locally.
4. Patient → Requests submits a confidential case reference, hospital, product, quantity and future deadline. Hospital staff verify or reject and assign priority. Staff can also create requests. Choose two units with one available to exercise both paths in a test installation.
5. In Requests, bank staff select a label to reserve. Shortages invite consenting donors using exact group and distance as recruitment criteria only. Donor → Alerts accepts a visit before the deadline or declines. Confirm appointment arrangements directly with the centre. Acceptance pauses availability. A donor must deliberately opt back in.
6. At the bank record professional screening, collection into quarantine, testing, processing and clearance separately. Failure defers the visit. Only staff can approve. Reserve the cleared unit, then approve and issue each reserved label from Inventory. Hospital staff acknowledge receipt per label. The final receipt closes the request.
7. Export CSV from tables or use Print / PDF with the browser's PDF destination. Protect exported files. Use the audit log to follow status changes. Use Settings to change passwords, or delete personal accounts after resolving requests.
8. Forecast accepts a UTF-8 CSV per bank, group and component with header `date,demand,inventory,shortage,expiring`. Provide consecutive YYYY-MM-DD dates and non-negative integer counts ending within 30 days. Upload a complete replacement history for each update. The scheduled job recalculates from the latest imported history. It cannot acquire missing observations.

### Mobile and notifications

Run `cd mobile && npm ci`, set `EXPO_PUBLIC_WEB_URL` to the trusted HTTPS origin serving LifeLink without a path, then run `npm start` or build Android using Expo development tools. The React Native WebView uses the shared dashboard. SecureStore holds the refresh token. Location is permission-gated and manual entry is supported. Local notifications require a running client. For optional background publishing configure NTFY_URL and NTFY_TOKEN for the worker and opt in via donor settings. Use a private self-hosted server with per-topic access controls. Subscribe separately using an authorized ntfy client and the private topic shown in Settings. A successful publish cannot confirm device receipt. Messages already published cannot be recalled. FCM is not configured.

### Validation

- `./test.sh` creates and removes a separate PostgreSQL database. `.venv/bin/python -m pytest -q` uses temporary SQLite instead.
- `npm --prefix frontend test` and `npm --prefix frontend run build` exercise utilities and the production bundle.
- Install Playwright in the venv and Chromium at /usr/bin/chromium. Start `API_URL=http://127.0.0.1:8011 npm --prefix frontend run dev -- --port 5175 --strictPort`. Run `./browser.sh` separately. This disposable browser test uses generated accounts and disables external tiles.
- In mobile run `npx expo export --platform android --max-workers 2` for a JavaScript bundle check. An export is not an APK.

See [technical report](docs/report.md), [verification](docs/tests.md) and [API](docs/api.md).

## Repository map

| Directory | Purpose |
|---|---|
| backend | FastAPI application, SQLAlchemy storage, forecasting, partner adapter and Celery tasks |
| frontend | React dashboard, custom illustration, Vite tooling and Nginx |
| mobile | Expo Android client and lockfile |
| migrations | Initial PostgreSQL schema and unique indexes |
| tests | Pytest workflow and Playwright browser tests |
| docs | Architecture, data dictionary, API contract, verification and [sign-in screenshot](docs/login.png) |
