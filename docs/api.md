# Interfaces and data dictionary

FastAPI exposes /docs and /openapi.json directly on port 8000. The Nginx origin exposes only /api and /ws. Send JSON and protect Authorization headers. Invalid requests return 422, unauthorized sessions 401, prohibited actions 403, conflicts 409 and throttling 429. The service accepts no cross-origin configuration by default. Use a same-origin reverse proxy. Bearer credentials are never automatic browser cookies.

## Sessions

POST /api/auth/register accepts name, email, password (at least ten characters) and role (patient, donor, hospital or bank). Donor registration also needs group and optionally consent, available, lat, lon, limit and push. Institutions supply city, document reference, public phone, lat and lon. They receive pending until the administrator independently verifies them. Login with email and password at POST /api/auth/login. POST /api/auth/refresh rotates a refresh token in the refresh field. Successful sessions yield access (15 minutes) and refresh (seven days). Send Authorization with scheme Bearer and the access token. A new session invalidates the previous one.

GET /api/dashboard returns me, orgs, stock, cases, units, alerts, accounts, reports and events scoped to the principal. Send the access token as the first WebSocket frame to /ws. The server sends refresh on connection and event count changes. Refetch the authenticated snapshot. The socket signal does not include donor or patient records. The revision counter is global, so unrelated updates can trigger refetches.

## POST /api/actions/{action}

Use JSON, even for empty bodies. IDs are opaque strings. Date fields are UTC Unix seconds. Every mutation returns an id. Name the target with id unless indicated below.

| Scope | Actions and parameters |
|---|---|
| Any | logout, changePassword (password, newPassword) |
| Patient or donor | delete anonymizes credentials and profile while preserving audit links |
| Administrator | approve, suspend, restore with account id |
| Bank or hospital manager | inviteStaff (name, email, password), removeStaff (staff id) |
| Patient or hospital | request (hospital id in hospital, ref, group, component, count, due), cancel (case id) |
| Hospital | verify (case id, priority Emergency/Urgent/Routine), reject (case id), receive (issued unit id) |
| Bank | stock (code, group, component, collected, expires), confirm, quarantine, unreserve, issue (unit id), reserve (case id and unit id in unit), declineStock (case id) |
| Donor | preferences (group, consent, available, limit, lat, lon, push), accept (invitation id and visit time in due), decline, withdraw |
| Bank visit | screen, collect (invitation id and stock fields), test, process, clear or fail with invitation id |
| Bank planning | forecast (group, component, csv string), read results from dashboard reports |

## Database

SQLAlchemy models use a string primary key and JSON payload per record. All include id and created. The application enforces references in a transaction, with Postgres advisory locking or SQLite immediate writers. SQL migration 001 adds uniqueness for email, bank label and case/donor. This compact design scans tables and serializes writes, which limits throughput. It does not provide foreign-key enforcement or multi-region guarantees.

| Table | Data and access |
|---|---|
| accounts | name, email, Argon2 hash, role, session nonce, active and verified status. Staff link to org. Institutions have public coordinates and encrypted document reference. Donors have encrypted point, consent flags and optional encrypted topic. |
| requests | owner, hospital, encrypted ref, component, group, count, priority, due, status, search radius, nearby and received counts |
| units | bank, code, group, component, collected, expires, confirmed, status, linked case, hold deadline until and source invitation |
| invitations | donor, case, bank, radius, status, optional appointment, unit and delivery state |
| events | actor, action and target. Actions are logged, without a full record of old and new values. |
| forecasts | bank, group, component, encrypted daily CSV history and result with scores, history and projections |

## External data

No approved government connection was supplied. The optional partner adapter accepts authorized cleared-stock CSV exports with header `label,group,component,collected,expires,status`. Use ISO timestamps with UTC offsets and exact status Cleared. Run `./run.sh -m backend.adapter FILE.csv` with the local API running. The operator confirms and authenticates. It creates one unit per successful row and stops at the first rejected row. Check prior rows before retrying. There is no scraping, synchronization, reconciliation of deletions or government endorsement.
