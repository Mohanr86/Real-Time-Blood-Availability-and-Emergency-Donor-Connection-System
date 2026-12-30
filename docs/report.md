# LifeLink technical report

## Abstract, problem and objectives

A caller who learns that a bank has stock still needs confirmation that it is current, has not been reserved, and can be released. Independent phone calls and disconnected listings make these facts difficult to coordinate. LifeLink combines a staff-maintained stock ledger with time-limited holds and hospital acknowledgments. It adds a separate voluntary recruitment path when reported supply falls short. A new donation cannot enter ordinary stock until authorized staff record the required outcomes. Human clinical review remains mandatory. Existing emergency coordination must continue in parallel.

## Requirements and scope

Patients can submit and follow their own cases. A hospital must verify a case before recruitment. Only a verified nearby bank can reserve its own fresh matching stock. A donor must opt in, share coordinates, declare availability and remain within notification limits. An administrator verifies institutions and controls access. An institution manager grants individual staff credentials. Staff may evaluate historical demand separately from emergency decisions.

Security objectives include least privilege, encrypted sensitive references and location, short-lived credentials, and no public personal details. Consistency takes precedence over throughput. Reconciliation runs every five seconds and connected clients check for event changes about once a second. This is a design interval, not a response-time guarantee. The settings in .env.example control distance stages in km, expansion delay, freshness and hold duration in seconds. Use positive ascending radii. A stale unit requires reconfirmation. All eight ABO/Rh combinations and five listed components are selectable. Exact group equality is a recruitment filter, never a compatibility determination.

## Background reading

- [WHO, Blood donor selection: guidelines on assessing donor suitability for blood donation, 2012](https://www.who.int/publications/i/item/9789241548519) describes professional donor assessment. LifeLink records outcomes only and does not encode eligibility rules.
- [Hyndman and Athanasopoulos, Forecasting: Principles and Practice, third edition, §5.10](https://otexts.com/fpp3/tscv.html) explains why temporal order matters. The demo uses a chronological holdout. Rolling-origin evaluation would provide stronger evidence.
- [PostgreSQL 16, Explicit Locking](https://www.postgresql.org/docs/16/explicit-locking.html#ADVISORY-LOCKS) explains cooperative transaction locks. All application writers participate in the same lock. External direct SQL writers would invalidate that assumption.
- [PostGIS ST_DistanceSphere](https://postgis.net/docs/ST_DistanceSphere.html) returns approximate spherical distance. Straight-line distance is not travel time.

## Architecture

```mermaid
flowchart LR
  Expo[Expo WebView and SecureStore] --> N[Nginx]
  Browser --> N
  N -->|API and WebSocket| F[FastAPI and SQLAlchemy]
  F --> DB[(PostgreSQL and PostGIS)]
  F --> ML[Forecast pipeline]
  Beat[Celery Beat] --> Redis --> Worker
  Worker --> DB
  Worker --> ML
  Worker --> PrivateNTFY
  ML --> Joblib
```

## Use cases and context DFD level 0

```mermaid
flowchart LR
  Patient -->|request| L((LifeLink))
  L -->|status| Patient
  Hospital -->|verification and receipt| L
  L -->|progress| Hospital
  Bank -->|clearance and inventory| L
  L -->|holds and planning| Bank
  Donor -->|consent and response| L
  L -->|invitation| Donor
  Admin -->|approval| L
  L -->|audit| Admin
```

## DFD level 1

```mermaid
flowchart LR
  Credentials --> Auth --> Accounts[(Accounts)]
  Auth --> Cases --> Requests[(Requests)]
  Requests --> Allocation
  Allocation <--> Stock[(Units)]
  Allocation --> Recruitment --> Alerts[(Invitations)]
  Stock --> Planning --> Reports[(Forecasts)]
  HistoryCSV --> Planning
  Allocation --> Audit[(Events)]
  Recruitment --> Audit
  Audit --> Refresh --> Dashboard
```

## DFD level 2 and activity diagram

```mermaid
flowchart TD
  Verified --> Match[Filter verified nearby banks and fresh units]
  Match --> Need{Enough stock?}
  Need -->|Yes| Hold[Bank selects available unit under lock]
  Need -->|No| Consent[Filter consent, location, group and daily limit]
  Consent --> Invite[Invite nearest donors]
  Invite --> Response{Accepted?}
  Response -->|No| Expand[Expand to next radius or escalate]
  Expand --> Consent
  Response -->|Yes| Visit --> Screen{Professional review passed?}
  Screen -->|No| Defer
  Screen -->|Yes| Collect --> Quarantine --> Test{Testing and processing passed?}
  Test -->|No| Defer
  Test -->|Yes| Clear[Staff clearance] --> Match
  Hold -->|Timeout or cancellation| Return[Release valid units]
  Hold --> Issue --> Receipt --> Complete{All units received?}
  Complete -->|No| Match
  Complete -->|Yes| Close[Close case and stop outstanding alerts]
```

## Logical ER diagram

```mermaid
erDiagram
  ACCOUNT ||--o{ ACCOUNT : employs
  ACCOUNT ||--o{ REQUEST : owns
  ACCOUNT ||--o{ UNIT : manages
  REQUEST o|--o{ UNIT : reserves
  REQUEST ||--o{ INVITATION : recruits
  ACCOUNT ||--o{ INVITATION : receives
  INVITATION o|--o| UNIT : yields
  ACCOUNT ||--o{ FORECAST : evaluates
  ACCOUNT o|--o{ EVENT : performs
```

## Class diagram

```mermaid
classDiagram
  Record : string id
  Record : JSON data
  Record <|-- User
  Record <|-- Unit
  Record <|-- Case
  Record <|-- Report
  Record <|-- Event
  Record <|-- Alert
  Form : blood()
  Form : preferences()
  Form : coords()
```

## Sequence and complete workflow

```mermaid
sequenceDiagram
  Patient->>API: Submit request
  Hospital->>API: Verify and assign priority
  API->>DB: Search stock and consented donors
  Bank->>API: Reserve available label
  opt Shortage
    API-->>Donor: Invitation
    Donor->>API: Accept visit
    Bank->>API: Screening and collection
    Bank->>API: Testing, processing and clearance
    Bank->>API: Reserve newly cleared unit
  end
  loop Per reserved unit
    Bank->>API: Approve and issue
    Hospital->>API: Acknowledge receipt
  end
  API->>DB: Close when complete and stop invites
  API-->>Patient: Refresh case status
```

## Planning method

Each series is scoped by bank, group and component. The importer removes exact duplicate records and rejects missing dates, negative counts, non-finite values and inconsistent daily spacing. Features are weekday, month, previous demand, trailing seven and fourteen day averages, and prior inventory, shortage and expiration counts. After a 14-day warmup the earliest 80% train the models and the latest observations compare one-day predictions. The seven-day moving average, ordinary linear regression and 60-tree random forest compete on mean absolute error. Root mean squared error is also reported. The selected approach is refit to all rows. Validation scores are used for selection and are not independent test estimates.

Recursive projections estimate cumulative demand. Remaining stock subtracts known expirations and predicted consumption from currently confirmed stock. Positive shortfall indicates possible replenishment needs. No incoming supply is assumed. The 30-day view requires 120 observations. With fewer than 42 observations no forecast is displayed. Illustrative evaluation is in tests.md. Multi-step errors, changing clinical practice and small samples limit reliability. Never use these estimates for patient prioritization.

## Development checklist and remaining work

- [x] Stock, holds, stale and expiry controls, cancellation, event refresh and reports.
- [x] Donor privacy, distance escalation, opt-out and appointment workflow.
- [x] Verified requests through partial and final receipt, deferral and release checks.
- [x] Institutional approval, staff administration, account controls and audit trail.
- [x] CSV evaluation, model selection, visualization and scheduled task implementation.
- [ ] Connect an authorized private push service and test device delivery, failures and channel revocation. Validate external map availability and native device behavior.
- [ ] Complete Tamil text coverage, independent native screens, email recovery, appointment capacity management, signed document uploads, full configuration UI and formal transfer records. Current transfer coordination uses reservation, issue and receipt. A reference is recorded instead of uploading documents.
- [ ] Replace scan-based JSON storage and cooperative locks with normalized constraints and granular locking before scaling. Use a restricted DB role, managed secrets, durable rate limits, TLS, external audit retention, data retention policies and independent security review. The Compose DB account is privileged. Contact fields and email are not encrypted at field level. Deletion anonymizes the profile and retains linked operational history. Exports require access controls outside the app.
- [ ] Obtain approved data agreements, verify institutional evidence, validate forecast performance on local histories and obtain legal, security and professional review. No official live feed or clinical certification is claimed.
