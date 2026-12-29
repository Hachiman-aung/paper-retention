# DocuFlow Records Management — Product & Build Spec

> **How to use this file:** Put it in the repo root (as `SPEC.md`). Tell your AI coding tool: *"Read SPEC.md fully. Work one milestone at a time from Section 14. Do not start the next milestone until the current one's acceptance criteria pass."*
> Anything marked **[DECISION NEEDED]** is unresolved — ask me before assuming.

---

## 1. Overview

DocuFlow is a full-stack **document registration, approval, retention, and disposal** system for an organisation's records office.

Lifecycle:

```
Register → Dept Head review → Audit & Compliance review → Finance–SPA review
→ Retention monitoring → Disposal eligibility review → Disposal authorization
→ Destruction record + evidence → Record closure → (Audit history throughout)
```

Sign-in is through **LDAP / Active Directory**. Roles and department access come from **AD groups**. Notifications go out through **Outlook (Microsoft Graph)** and **in-app**.

## 2. Current State (what already exists from the Manus build)

An earlier prototype exists. Treat it as a **starting point, not a finished product**.

| Area | Status |
|---|---|
| React + Vite (JSX) frontend: dashboard, registration, approval queue, retention, disposal, audit, admin screens | Works, but **local demo state only** (resets on reload) |
| Django + DRF backend: models, migrations, seed data, REST APIs, JWT, OpenAPI | Works (health, documents, schema endpoints tested) |
| Celery + Redis retention milestone task | Scaffolded |
| Docker Compose (Postgres, Redis, API, worker, beat, frontend) | Written, **never executed** (Docker was unavailable) |
| Frontend ↔ backend integration | **Not done** |
| Login UI / JWT storage | **Not done** |
| File upload | Visual placeholder only |
| Admin screens | Presentation only |
| Notifications (email + in-app) | **Not done** |
| Auto audit entries from UI actions | **Not done** |

**Main job now: make it a real, deployable, end-to-end system.**

## 3. Tech Stack (fixed)

**Frontend:** React 18, Vite, JavaScript/JSX, React Router, TanStack Query, React Hook Form + Zod, MUI (or keep current styling), Axios, Day.js, Recharts, Lucide React.
**Backend:** Django 5.2, Django REST Framework, Simple JWT, django-filter, drf-spectacular, django-cors-headers, django-auth-ldap, django-storages.
**Data/infra:** PostgreSQL 16 (SQLite only for quick smoke tests), Redis, Celery (worker + beat), S3-compatible storage (MinIO for dev; S3/R2/MinIO for prod), Docker Compose, Nginx, Gunicorn, Sentry, GitHub Actions.
**Testing:** pytest + Django test framework, Vitest + React Testing Library.

### Repository layout

```
backend/
  config/ (settings/base.py, development.py, production.py, urls.py, celery.py, wsgi.py)
  apps/ accounts, departments, documents, workflows, approvals,
        retention, disposal, notifications, audit_logs, reports
frontend/src/
  api/ app/ components/ layouts/ pages/ routes/ hooks/ utils/
  features/ auth, documents, approvals, retention, disposal, administration, audit
```

## 4. Core Principle: Nothing Hardcoded

**Document types, subtypes, departments, classifications, roles, AD group mappings, and workflow steps must live in PostgreSQL and be loaded through the API.**

- No type/subtype/department/AD-group names in frontend or backend business logic.
- Frontend dropdowns and filters render from API data.
- Renaming a department in admin updates it everywhere with no code change.
- Seed data is only an **initial import**, and must be repeatable (idempotent).

## 5. Users, Roles & Authentication

### Roles
Employee · Department Head · Audit & Compliance · Finance–SPA (one combined review group, **not** split) · Disposal Authority · System Administrator · Super Admin

### Authentication
- **LDAP/AD only for normal users. No local passwords.**
- Flow: user signs in with AD credentials → Django authenticates via LDAP → user/profile created or synced → AD groups map to app roles → department mapped from AD group or LDAP attribute → frontend receives JWT/session.
- Config via **environment variables** and **admin-editable mappings** (easily fixable):
  - LDAP/LDAPS URL, bind DN/password, user search base, group search base
  - Attribute mapping: username, email, display name, department
  - AD group → role mapping, AD group → department mapping
  - TLS/LDAPS certificate validation
  - Optional fallback account for admin/service use (local break-glass, disabled by default)
- Example mappings (illustrative only — real names to be supplied, never hardcode):

| AD group | App role |
|---|---|
| Records-Employees | Employee |
| Records-Department-Heads | Department Head |
| Records-Audit-Compliance | Audit & Compliance |
| Records-Finance-SPA | Finance–SPA |
| Records-Disposal-Authority | Disposal Authority |
| Records-System-Administrators | System Administrator |

### Authorization
- Backend (DRF) enforces **every** permission. Frontend only hides/shows UI.
- Role-based **and** department-based permissions.
- Permission keys: `document.create`, `document.view`, `document.edit`, `document.submit`, `document.approve`, `document.reject`, `document.download`, `retention.configure`, `retention.extend`, `disposal.request`, `disposal.approve`, `destruction.record`, `audit.view`, `system.configure`.

## 6. Master Data (database-driven, admin-managed)

### Initial seed

**Main types:** Financial Information · Company Information · HR · IT · Other

**Subtypes (from workbook "Suggested Retention Period" sheet):**
- *Financial Information:* Accounting & financial records; Financial statements & supporting schedules; Tax records, invoices & supporting documents; Procurement & supplier records; Inventory records; Bank/payment supporting documents
- *Company Information:* Contracts & agreements; Board minutes & governance records; Legal documents / litigation records; Routine operational documents; Routine operational documents – copies; Internal audit reports & working papers; Temporary administrative records
- *HR:* CV / Resume – unsuccessful applicants; Employment contracts; Payroll / salary records; Selected candidate CV; Tax-related employee records
- *IT:* Business-critical email; IT logs & security event logs; CCTV / physical security footage; Source code, system configuration & application backups; Customer/CRM master data & transaction history

**Departments:** IT · HR · Finance · Ecommerce · Supply Chain · Marketing · Operation · Facility · Merchandizing · MCS

**Operational owner groups** (from workbook process sheet): Finance–SPA, Audit & Compliance, Facility–Admin — model as departments/roles/responsible groups, preserving the approval sequence.

**Information classifications** (from "Definition" sheet):

| Classification | Sensitivity | Visibility |
|---|---|---|
| Highly Confidential | Critical | Only selected and designated persons |
| Confidential | High | Session, department, or selected group |
| Internal Use | Medium | All employees |
| Public | Low | Employees and public |

> ⚠️ **The source Excel workbook was NOT included in the conversation.** The suggested retention values (e.g. "Contracts & agreements = contract period + 7 years", "Accounting & financial records = 7 years") come from it. Attach the workbook or provide the retention values before building the seed importer. Do **not** import the whole 1,048,555-row Data Retention Register sheet — it's mostly empty formatting. Use the "Suggested Retention Period" sheet as the clean source.

### "Other" type
Valid main type. When selected, user can add a free-text description or custom subtype (subject to admin config).

### Admin CRUD rules (types, subtypes, departments, classifications)
- Add, rename, deactivate, reactivate.
- **Deactivate, don't delete,** anything already used by a document (`active=false` hides it from new forms but keeps it on historical records/reports).
- Hard delete **only** if never used.
- Admin also configures: suggested retention guidance, AD group mappings, notification settings, workflow steps.

## 7. Document Registration

Fields:
- Employee/submitter (auto from login), department (dropdown from DB)
- Main type, subtype (dependent dropdown from DB)
- Description, record start date, record end date, calendar date
- Information classification, sensitivity level, visibility scope
- Authorized users/groups (where classification requires)
- File attachments (real upload — see Section 12)
- Metadata (e.g. reference number)

Rules:
- Selecting a subtype **immediately displays the suggested retention** (see Section 8).
- Reference number auto-generated (e.g. `DOC-2026-0148`).

## 8. Retention Management

**Suggested retention is guidance only — never an automatic rule.**

Display the suggestion in: registration form (right after subtype), document detail overview, approval screens, retention page, disposal review page.

Reminder text shown with it:
> *Suggested retention: 7 years. This is a reference suggestion only. Confirm the applicable business, legal, contractual, or regulatory requirement before final approval.*

Data model keeps these **separate**:

| Field | Meaning |
|---|---|
| `suggested_retention_period` | From master data; informational |
| `actual_retention_period` | Confirmed by responsible dept / authorized user |
| `retention_basis` | Business / legal / contractual / regulatory / other + justification |
| `retention_start_date` | Date from which actual period is counted |
| `retention_review_date` | Calculated review/expiry date |
| `retention_status` | Active · Extended · Eligible for review · Disposal approved · Closed |
| `legal_hold` | Boolean; blocks disposal |

Rules:
- The system **must not auto-destroy** or auto-authorize disposal when the period elapses — it only flags eligibility and notifies.
- Retention can be extended or ended by authorized users, with reason, audited.
- Periods like "contract period + 7 years" need a representation that supports a variable base (e.g. `base_event` + `years`).

**[DECISION NEEDED]** Can any authorized application user change suggested → actual period, or only administrators / retention officers? (Assumed: authorized users, controlled by AD roles. Confirm.)

## 9. Approval Workflow

Order: **Department Head → Audit & Compliance → Finance–SPA** (steps are configurable in admin).

- Each step: approve, reject/return with mandatory reason, resubmit path.
- Approval screens show suggested retention before approving.
- Every decision stores: approver, decision, comment/reason, timestamp, IP/session info, and creates an audit entry.
- **An email is never the approval itself** — decisions happen only inside the app.

## 10. Disposal & Closure

1. System flags **disposal eligibility** (retention elapsed, no legal hold).
2. Disposal request created → **Disposal Authority** reviews supporting info + record history vs. suggested/actual retention.
3. Approve or reject (reason required).
4. On approval, record **destruction**: date, responsible person, authorization reference, evidence upload, disposal status.
5. Record closed. Destruction records are **immutable/restricted**.

## 11. Notifications (Outlook + In-App)

Every workflow event creates **both** an in-app notification and an Outlook email with a direct link to the required action.

### Events and recipients (resolved from DB + AD mapping, never hardcoded names)

| Event | Recipients |
|---|---|
| Department review required | Dept Head of the document's department |
| Audit review required | Audit & Compliance users |
| Finance–SPA review required | Finance–SPA users |
| Returned for correction | Original submitter |
| Resubmitted | Current reviewer + next-stage users |
| Retention review required | Dept owner, retention officer, authorized higher role |
| Retention nearing expiry | Record owner, dept head, Audit & Compliance, retention admins |
| Disposal decision required | Disposal Authority |
| Disposal approved/rejected | Requester, dept head, audit users |
| Destruction completed | Owner, Audit & Compliance, admins |
| Workflow overdue | Current responsible role, higher role, admins |

- "Head or higher role" = responsible dept head + configured higher-authority role + retention/system admins + individually assigned reviewer.
- **De-duplicate**: a user in multiple matching groups gets one email.

### Email via Microsoft Graph (not Outlook passwords)
Env vars: `MICROSOFT_TENANT_ID`, `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET`, `MICROSOFT_SENDER_EMAIL`, `MICROSOFT_GRAPH_SCOPE`. Disabled safely until configured. LDAP/AD = login; Graph = email only.

### Delivery flow
```
Workflow transition saved → audit entry created → in-app notification created
→ Celery email task queued → Graph sends email → result stored → retry on failure
```
Retry temporary failures; record permanent failures for admins. Email outage must never block an approval.

### Notification data model
`recipient, type, title, message, document, workflow_step, read/unread, email_status, created_at, sent_at, failure_message`

### UI
Bell icon, unread count, list, read/unread, mark all as read, deep link to the task, email delivery status where useful.

### Admin settings
Email on/off, in-app on/off, reminder timing, overdue escalation timing, which roles get which notification, sender mailbox, immediate vs digest, user muting of **non-critical** reminders only (critical workflow notifications can't be disabled by users).

### Example email
```
Subject: Retention review required — DOC-2026-0148
A document is waiting for your retention review.
Document: Annual procurement assessment · FY25
Reference: DOC-2026-0148 | Department: Finance
Suggested retention: 7 years | Current stage: Retention review
Due date: 04 July 2026
[Review document]
```

## 12. Files, Security & Audit

**Files:** durable object storage (MinIO dev / S3-compatible prod); server-side validation of MIME type + extension; checksum for integrity; version history; ClamAV scanning; signed download URLs; access control by classification; download/preview tracking; optional OCR (Tesseract) later.

**Security:** HTTPS; server-side permission checks only; JWT expiry + refresh rotation; rate limiting; CSRF where applicable; soft deletion; DB backups; field-level protection for sensitive data; separate admin vs operational permissions; strong `DJANGO_SECRET_KEY`; restricted `ALLOWED_HOSTS`; no production credentials in the repo; `DEBUG=0` and strict CORS in production.

**Audit:** every important action (register, submit, approve, return, retention confirm/extend, disposal decision, destruction, admin changes, downloads) creates an **automatic, append-only** audit entry with actor, IP, timestamp, event code. Exposed read-only. Add DB-level append-only controls for regulated use.

## 13. API Overview (existing)

| Resource | Endpoint |
|---|---|
| Departments | `/api/departments/` |
| Roles | `/api/roles/` |
| Document types | `/api/document-types/` |
| Documents | `/api/documents/` |
| Approvals | `/api/approvals/` |
| Workflow templates / steps | `/api/workflow-templates/`, `/api/workflow-steps/` |
| Retention rules / schedules | `/api/retention-rules/`, `/api/retention-schedules/` |
| Disposal requests | `/api/disposal-requests/` |
| Destruction records | `/api/destruction-records/` |
| Audit | `/api/audit/` (read-only) |
| Auth | `/api/token/` |
| Docs / health | `/api/docs/`, `/api/schema/`, `/health/` |

Lifecycle actions: `POST /api/documents/{id}/submit_for_review|approve|reject|request_disposal/`, `POST /api/approvals/{id}/decide/`, `POST /api/disposal-requests/{id}/decide/`.

**To add:** notifications endpoints, master-data admin CRUD, classification endpoints, AD-group-mapping endpoints, file upload/download, current-user/permissions endpoint.

> Existing code: **read access is open without auth** for local exploration. This must be locked down.

## 14. Build Milestones (do in order)

Each milestone ends with: migrations applied, tests passing, app runs under Docker Compose, short note of what changed.

**M0 — Make it run.** Run `docker compose up --build` for real; fix whatever breaks. Verify migrations, seed, health, Swagger. Remove open unauthenticated access.

**M1 — Master data from DB.** Add/verify models: main type, subtype, department, classification (+ `active` flags). Idempotent seed/import command. Admin CRUD + deactivation rules. Frontend dropdowns render from API; remove all hardcoded lists.

**M2 — Auth (LDAP/AD).** `django-auth-ldap` with env config, user sync, AD group → role/department mapping stored in DB and admin-editable. Login screen, JWT handling, token refresh, route guards, `/me` + permissions endpoint. Provide a mock/dev LDAP (e.g. OpenLDAP container) so it's testable without the real AD.

**M3 — Persisted registration + files.** Registration form → API. Real file upload to MinIO/S3 with validation + checksum. Classification fields. Suggested-retention display on subtype select.

**M4 — Approval workflow persisted.** Configurable steps, approve/return/resubmit, mandatory reasons, approval records, status changes, permission enforcement per role/department. Auto audit entries.

**M5 — Retention.** Actual vs suggested retention fields, basis, start date, review date calc, extend/end, legal hold, eligibility flagging via Celery beat.

**M6 — Disposal & closure.** Eligibility → disposal request → Disposal Authority decision → destruction record + evidence → closure. Immutable destruction records.

**M7 — Notifications.** In-app model + bell UI first, then Celery + Microsoft Graph email, dedupe, retries, failure logging, admin notification settings, overdue/escalation scheduling.

**M8 — Admin & reporting.** User/role/mapping admin, notification settings, audit report, CSV/PDF export, activity dashboard.

**M9 — Production hardening.** Production Docker/Nginx/Gunicorn, secrets via env, HTTPS, Sentry, backups, rate limiting, ClamAV, GitHub Actions CI, README with deploy steps.

## 15. Acceptance Criteria (global)

- [ ] Reloading the browser never loses data; all actions persist in PostgreSQL.
- [ ] Zero hardcoded types, subtypes, departments, or AD group names in source (search the codebase to confirm).
- [ ] Renaming a department/type in admin shows everywhere without a deploy.
- [ ] Deactivated master data is hidden in new forms but intact on old records.
- [ ] A user without the right role/department gets **403 from the API**, even if they call it directly.
- [ ] Login works only via LDAP/AD (plus the optional disabled-by-default break-glass).
- [ ] Every workflow transition produces an audit entry and the right in-app + email notifications, with no duplicates.
- [ ] Email failure doesn't block or roll back an approval; failures are logged and retried.
- [ ] No record is ever auto-destroyed; disposal always needs Disposal Authority approval and respects legal hold.
- [ ] Suggested retention is shown but can be overridden (per the decision in Section 8) with a recorded basis.
- [ ] `docker compose up --build` brings up the full stack from a clean machine using only `.env.example` + README.
- [ ] No secrets, demo passwords, or `DEBUG=1` in production config.

## 16. Open Questions / Things To Supply

1. **[DECISION NEEDED]** Who may override suggested → actual retention: any authorized user, or admins/retention officers only?
2. **Real AD group names**, LDAP server details, search bases, and department attribute (or use the dev OpenLDAP mock until then).
3. **Microsoft Graph / Entra ID app registration** and the sender mailbox (e.g. a records-office address).
4. **The source Excel workbook** (retention periods and definitions) — it wasn't included.
5. Notification timing defaults (reminder days before expiry, overdue threshold) and digest preference.
6. Whether "Other" allows free-text custom subtypes or admin-only subtypes.

## 17. Notes on Known Prototype Issues

- Demo admin credentials from the prototype (`mya.aung` / `ChangeMe123!`) and the `seed_test_accounts` command are **local-testing only**. They must not exist in production, and should disappear once LDAP is the login path.
- Vite HMR was disabled by default for the Manus preview (`hmr: process.env.VITE_HMR === 'true'`). For normal local dev, run `VITE_HMR=true npm run dev`.

## 18. Rules for the AI Coding Agent

- Follow this spec; if something conflicts or is missing, **ask** instead of inventing.
- Work **one milestone at a time**; don't refactor unrelated code.
- Write tests alongside features (pytest, Vitest).
- Enforce permissions in the backend, always.
- Never hardcode master data or secrets; use the DB and env vars.
- Keep migrations clean and seed commands idempotent.
- Update the README whenever setup or run steps change.
- After each milestone, summarize: what changed, how to run it, what's still not done.
