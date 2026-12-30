# Verification record

These are academic development checks. Pytest fixtures use generated credentials and synthetic inventory in a separate temporary database. No live patient, institution, donor or authorized demand dataset was supplied.

| ID | Module and input | Expected | Observed | Status |
|---|---|---|---|---|
| P1 | test_care_chain, one cleared unit and one new donation for a two-unit request | Only verified hospital can approve. One of two concurrent reservations wins. No release from quarantine before checks. Both receipts close the case. | HTTP 200 and 409 in the race, premature clearance denied, final state Fulfilled. WebSocket refresh arrived. Cancel restored a subsequent hold. Forecast returned 30 days on 125 synthetic rows. | Pass |
| P2 | test_insufficient, 10 history rows | Suppress forecast | Insufficient Historical Data. | Pass |
| P3 | test_rotation, replay rotated token and anonymous request | Reject both | Both 401 | Pass |
| P4 | test_inventory_timeouts, expired product and expired hold | Exclude expired product, release valid unit | Expired and Available | Pass |
| P5 | test_radius_and_push, opt-in donor about 7.8 km away, simulated connection failure | Expand after interval, prevent duplicate, log failure, allow decline | One invitation at 10 km, Failed then Declined | Pass |
| P6 | test_invalid_credentials, unknown login and public admin registration | Reject both | 401 and 422 | Pass |
| P7 | test_staff, delegated employee then revoked | Scope dashboard, prevent nested delegation, invalidate session | Hospital scope, 403 then 401 | Pass |
| V1 | Vitest, 1 degree longitude on equator | About 111.195 km | Within tolerance | Pass |
| V2 | Vitest, two plasma groups and case-insensitive city query | Single group result | One result | Pass |
| B1 | Chromium, five role sessions and navigation through every visible link | Authorized headings and connected status, no page exceptions or horizontal document overflow | All five passed including 390px donor view | Pass |
| D1 | PostgreSQL custom-format backup of empty operational schema and restore into new database | Readable restored accounts and spatial functions | 0 accounts and PostGIS 3.4 | Pass |
| M1 | Expo Android export | Bundle without compiler error | Hermes bundle and metadata generated | Pass |

Pytest on PostgreSQL completed seven tests with two dependency deprecation warnings. Vite production build completed with chunk-size and ignored library directive warnings. Mobile export was performed without an Android device. B1 uses SQLite and suppresses external tiles. P1 exercises the complete sequence at API level, not by clicking every form. D1 did not test recovery of populated encrypted records. No live push, external inventory connection, physical GPS permission flow, production load, penetration audit, independent model validation, password recovery delivery, or full disaster recovery exercise was performed.

## Synthetic model evaluation
Development fixture only. 125 daily observations ending yesterday, demand = (7 i mod 19) + (i mod 7) for day offsets i descending from 125 to 1. No claim about real demand.

| Model | MAE | RMSE |
|---|---|---|
| Moving average | 5.137 | 6.211 |
| Linear regression | 3.51 | 4.253 |
| Random forest | 1.741 | 2.4 |

Selected by validation MAE on this fixture only — Random forest.

## Compose smoke checks

The Nginx web page rendered in Chromium. A request through Nginx to /api/dashboard without credentials returned 401 as expected. The API started, PostgreSQL health check passed, and the Celery worker returned pong through Redis. The operational database contained zero accounts and zero units. Replaying all seven backend tests inside the API image with a temporary SQLite database also passed, with three dependency warnings including a pandas timedelta spelling deprecation. This checks the installed container dependencies separately from the host PostgreSQL test. The backend Ruff check passed.

## Mobile update

All five roles passed browser navigation at 320, 390 and 1320 CSS pixels using an isolated test database. Chromium at 390 pixels also loaded the production demo for all five roles. Offline reload showed the reconnect message and retry returned to sign-in. After the hospital form was collapsed the patient and hospital paths were checked again. The standalone simulation passed 13 actions and reset when its HTML was loaded into Chromium. This browser blocks direct file navigation. The web build, both Vitest tests and Expo Android and iOS exports passed. The optional HTTPS Compose configuration passed syntax validation with a placeholder domain. No public server, device installation, native signing or app store submission was tested.
