# VULNASYS v2.0 — Phase 1 Implementation Plan

**Status:** Draft for approval — no files have been modified.
**Prepared:** July 9, 2026
**Baseline reviewed:** commit `3b3c086` ("Initial VULNASYS v1.0"), verified against working tree (working-tree diff is a CRLF/LF line-ending artifact only — content is byte-identical to the audited codebase; confirmed via checksum on `bootstrap.py` and diff inspection of `config.py`/`requirements.txt`).

---

## 0. Scope decision — read this first

The request was "beginning VULNASYS Version 2.0, Phase 1." The audit report's own roadmap (Section 19) sequenced work as v1.0 = Foundation & Trust, v2.0 = Core VAPT Workflow. The current committed baseline is what the audit assessed — none of the Foundation & Trust items (Section 17.1/17.2) have been implemented yet, only `git init` has happened.

**I'm treating "v2.0 Phase 1" as the Foundation & Trust hardening work (audit Section 17.1 + most of 17.2), not new VAPT features (evidence upload, report generation, CVSS persistence, multi-tenancy).** Rationale, stated plainly in the audit and worth repeating: building attachments, reports, or AI features on top of broken auth, unindexed tables, and a data-scoping bug that leaks findings across projects means redoing that work once the foundation is fixed under it. If your intent for "Phase 1" was actually the first slice of *new features*, tell me and I'll redraft — but I'd recommend against it for the reason above.

**Explicitly out of scope for this Phase 1:** evidence/attachment storage, CVSS score persistence, report generation (PDF/DOCX), MFA, SSO/SAML, multi-tenant organization model, client portal, full CWE/OWASP/MITRE reference tables, frontend design-system rebuild. These are Phase 2+.

---

## 1. Architecture recap (confirmed by direct re-read)

- **Backend:** FastAPI 0.110 + SQLAlchemy 2.0 (typed models, `DeclarativeBase`) + Pydantic 2.6, SQLite (`vulnasys.db`), custom cookie-session auth (no library), 4 hardcoded roles enforced via per-endpoint string checks or the `require_role()` dependency factory. No migration tool — schema is created via `Base.metadata.create_all()` on every boot.
- **Frontend:** Create React App + React 19 + react-router-dom 7 + axios, no state management library, no design system, all styling inline.
- **Data model:** 7 tables — `users`, `roles`, `sessions`, `projects`, `assets`, `asset_users` (join table), `findings`. No `organizations`, no `clients`, no `attachments`, no `audit_log`.
- **New since the audit:** the repo is now under git, with a remote at `github.com/techcivvarione/vulnasys`. No `.env` file, no CI config, no Dockerfile exist yet.

This matches the audit exactly — nothing has drifted.

---

## 2. Files that will change

### 2.1 Configuration & secrets
| File | Change |
|---|---|
| `backend/app/core/config.py` | Replace hardcoded constants with a `pydantic-settings` `Settings` class reading from environment variables. `DATABASE_URL`, `COOKIE_SECURE`, `SESSION_EXPIRE_MINUTES`, `DEBUG` all become env-driven with safe production defaults (`COOKIE_SECURE=True`, `DEBUG=False`). |
| `backend/.env.example` *(new)* | Documents required env vars without real values. |
| `.gitignore` | Already excludes `.env` — verify Postgres connection strings and any new secrets are covered. |

### 2.2 Authentication & security
| File | Change |
|---|---|
| `backend/app/auth/router.py` | `login()` changes from query-param args to a Pydantic `LoginRequest` body model. Add CSRF token issuance on login. Wire rate limiting onto `login`, `change-password`, `set-password`. |
| `backend/app/db/bootstrap.py` | Replace hardcoded `DEFAULT_ADMIN_PASSWORD = "Admin@123"` with a randomly generated one-time credential, printed to server logs/console on first boot only, with `must_set_password=True` enforced (currently `False`). |
| `backend/app/core/config.py` | `COOKIE_SECURE` becomes env-driven (see 2.1). |
| `backend/app/main.py` | Add CSRF middleware, rate-limit middleware/exception handler, CORS origins made env-driven instead of hardcoded to `localhost:3000`. |
| `backend/app/auth/deps.py` | Add `response_model` typing consistency fix for `/auth/me` (see 2.4). |
| *(new)* `backend/app/core/rate_limit.py` | Rate limiter configuration (slowapi or custom). |
| *(new)* `backend/app/core/csrf.py` | CSRF token generation/validation helpers. |
| `frontend/src/pages/Login.js`, `frontend/src/auth/useAuth.js` | Change `api.post("/auth/login", null, { params: {...} })` to send a JSON body. |
| `frontend/src/api/client.js` | Add CSRF token header injection (read token from response/cookie, attach to subsequent mutating requests). |

### 2.3 Data-scoping bug fix (cross-project/asset leak)
| File | Change |
|---|---|
| `backend/app/api/assets.py` | `list_assets()` gains a `project_id: int | None = None` query parameter; when present, filter the query by it. |
| `backend/app/api/findings.py` | `list_findings()` gains an `asset_id: int | None = None` query parameter; when present, filter by it. |
| `frontend/src/pages/Assets.js`, `frontend/src/pages/Findings.js` | No change needed to the calls themselves (they already send the query param) — but add a regression check that the returned data is actually scoped. |

### 2.4 Role-shape inconsistency fix
| File | Change |
|---|---|
| `backend/app/auth/router.py` | Add an explicit `response_model=UserResponse`-shaped return (or a dedicated `MeResponse`) to `read_me()` so `/auth/me` returns `role` as a string, consistent with `/auth/admin/users`. |
| `frontend/src/pages/Profile.js`, `frontend/src/components/Header.js` | Change `user?.role?.name` → `user?.role` to match the corrected string shape. |
| `frontend/src/components/Sidebar.js` | `user?.role === "Admin"` check now works correctly against the fixed shape — no change needed there, but add a test asserting it renders for Admin. |

### 2.5 Dead-field bug fix (CWE/OWASP not persisting)
| File | Change |
|---|---|
| `backend/app/models/finding.py` | Add `cwe_id: Mapped[str \| None]` and `owasp_category: Mapped[str \| None]` as real mapped columns (nullable `String`). |
| *(new)* Alembic migration | `ALTER TABLE findings ADD COLUMN cwe_id VARCHAR(20), ADD COLUMN owasp_category VARCHAR(100)`. |

### 2.6 Database: SQLite → PostgreSQL + Alembic
| File | Change |
|---|---|
| `backend/requirements.txt` | Add `alembic`, `psycopg[binary]`, `argon2-cffi` (currently an undeclared transitive dependency — must be pinned explicitly), `pydantic-settings`, `slowapi`, a CSRF library, `pytest`, `pytest-cov`, `httpx`. |
| `backend/app/db/session.py` | `create_engine()` call updated for Postgres connection args (drop SQLite's `check_same_thread`). |
| `backend/app/db/init_db.py` | Remove `Base.metadata.create_all()` — schema creation becomes Alembic's responsibility exclusively. |
| *(new)* `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/versions/0001_baseline.py` | Alembic scaffolding + baseline migration reflecting the current schema. |
| *(new)* `backend/alembic/versions/0002_add_indexes.py` | Adds indexes on `assets.project_id`, `asset_users.asset_id`, `asset_users.user_id`, `findings.asset_id`, `findings.created_by`, `sessions.user_id`, `projects.created_by`. |
| *(new)* `backend/alembic/versions/0003_add_cwe_owasp_columns.py` | Section 2.5's schema fix. |
| *(new)* `backend/alembic/versions/0004_add_audit_log.py` | New `audit_log` table (see 2.7). |
| *(new)* `backend/alembic/versions/0005_add_timestamps.py` | Adds `updated_at` to all tables that lack it. |

### 2.7 Audit logging
| File | Change |
|---|---|
| *(new)* `backend/app/models/audit_log.py` | New model: `id, actor_user_id, action, resource_type, resource_id, metadata (JSON), created_at`. |
| `backend/app/auth/router.py` | Emit audit events on login, logout, user creation, role change. |
| *(new)* `backend/app/core/audit.py` | Small helper to write an audit row without duplicating logic across routers. |

### 2.8 Logging
| File | Change |
|---|---|
| *(new)* `backend/app/core/logging.py` | Structured logging setup (JSON logs, request-id middleware). |
| `backend/app/main.py` | Wire logging middleware. |

### 2.9 Pagination/filtering (API-level only, no frontend UI in Phase 1)
| File | Change |
|---|---|
| `backend/app/api/projects.py`, `assets.py`, `findings.py`, `auth/router.py` (`list_users`) | Add `limit`/`offset` query params with sane defaults (e.g. `limit=50, offset=0`), return total count in a response envelope. |
| `backend/app/api/schemas/*.py` | Add a shared `PaginatedResponse[T]` wrapper schema. |

### 2.10 DevOps
| File | Change |
|---|---|
| *(new)* `backend/Dockerfile` | Backend container image. |
| *(new)* `frontend/Dockerfile` | Frontend build + static-serve container image. |
| *(new)* `docker-compose.yml` | backend + postgres + frontend, for local dev parity. |
| *(new)* `.github/workflows/ci.yml` | Lint + type-check + pytest (backend), lint + test (frontend), `alembic upgrade head` / `downgrade -1` check, all on PR. |
| `README.md` *(currently frontend-only)* | Add root-level setup instructions reflecting Docker Compose workflow. |

### 2.11 Housekeeping (small, low-risk, bundle with the above)
- Delete `backend/app/auth/-- SQLite.sql` (stray scratch file).
- Rename `_init_.py` → `__init__.py` across `models/`, `api/`, `auth/`, `core/`, `db/`, `deps/` (currently working by accident of Python's implicit namespace packages).
- Consolidate the three duplicated `get_db()` function definitions in `assets.py`, `findings.py`, `projects.py` into a single import from `db/session.py`.
- Move `VULNASYS_Audit_Report.docx` out of the repo root into a `docs/` folder (or out of git entirely) — it's currently sitting alongside source code in the initial commit.

---

## 3. Dependencies

**Backend — additions to `requirements.txt`:**
```
alembic==1.13.*
psycopg[binary]==3.1.*
argon2-cffi==23.1.0          # pin explicitly — currently undeclared, works by accident today
pydantic-settings==2.2.*
slowapi==0.1.9                # or hand-rolled rate limiter if this doesn't play well with FastAPI 0.110
starlette-csrf==3.0.*         # or fastapi-csrf-protect — needs a short spike to confirm cookie-session compatibility
pytest==8.*
pytest-cov==5.*
httpx==0.27.*                 # required for FastAPI's TestClient in recent versions
```
**Frontend:** no new npm packages required — `@testing-library/*` is already installed and unused; Phase 1 just starts using it.

**Infra:** Docker, Docker Compose, GitHub Actions (repo already has a GitHub remote, so Actions is the natural CI choice with zero new tooling to adopt).

**Dependency risk:** `starlette-csrf` / `fastapi-csrf-protect` need a short compatibility spike against the existing cookie-session (non-OAuth2) auth flow before committing to one — flagged as a risk in Section 4.

---

## 4. Risks

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| CSRF library doesn't cleanly integrate with the custom cookie-session auth (most CSRF libraries assume either pure-cookie or pure-header auth patterns) | Medium | Medium — could slip the schedule by a few days | Spike/prototype the CSRF integration first, in isolation, before touching `auth/router.py` for real. Fall back to a hand-rolled double-submit-cookie implementation if no library fits cleanly. |
| SQLite → Postgres migration loses or corrupts existing data if the local `vulnasys.db` has real records beyond the bootstrap admin | Low-Medium (unknown how much real data exists today) | High | Full `pg_dump`-equivalent export/verify step before cutover (Section 5). Confirm with you before running the migration against any environment with real data. |
| Fixing `list_assets`/`list_findings` scoping changes behavior for any code currently (accidentally) relying on seeing "everything" | Low | Medium | This is a security fix, not optional — but flag it clearly in the PR description and manually verify each role's expected visible set against the RBAC rules in Section 6 of the audit before merging. |
| Rate limiting misconfigured too aggressively, locking out legitimate users (including you, during testing) | Medium | Low | Start with generous thresholds (e.g. 10 attempts / 5 min) in a "log-only" mode before enforcing a hard block; tune based on observed traffic. |
| Removing `Base.metadata.create_all()` in favor of Alembic breaks first-time setup for anyone who hasn't run migrations | Medium | Medium | Document `alembic upgrade head` as a required setup step in the README and in `docker-compose.yml`'s backend entrypoint (run migrations automatically on container start). |
| Renaming `_init_.py` → `__init__.py` has some subtle import-resolution difference I'm not anticipating | Low | Low | Isolate this as its own small commit, run the full app locally before and after, revert trivially if anything breaks. |
| Scope creep — "Phase 1" pulls in Phase 2 work (e.g., someone wants CSRF *and* CVSS persistence "while we're in there") | Medium | Medium | This document is the scope boundary — anything not listed in Section 2 requires an explicit new approval. |

---

## 5. Migration strategy (SQLite → PostgreSQL + schema fixes)

1. **Baseline the schema in Alembic first, against SQLite, with zero data risk.** Run `alembic init`, then `alembic revision --autogenerate` against the current SQLite database to produce a migration that matches what already exists. Review the autogenerated migration by hand — autogenerate is not fully trustworthy for SQLite's looser type system.
2. **Stand up Postgres locally via `docker-compose`** alongside the existing SQLite-backed app — the two run in parallel, nothing about the current app changes yet.
3. **Apply the baseline + new migrations (indexes, cwe_id/owasp_category, audit_log, timestamps) to the empty Postgres instance.** Verify the resulting schema matches expectations with `\d` per table.
4. **Data migration:** write a one-off script (`backend/scripts/migrate_sqlite_to_postgres.py`, not part of the app, deleted after use) that reads every row from SQLite via SQLAlchemy and re-inserts into Postgres via SQLAlchemy, preserving primary keys (`SET SESSION_REPLICATION_ROLE = replica` equivalent, or explicit ID preservation, so foreign keys stay valid). Run it against a **copy** of the current `vulnasys.db`, never the live file.
5. **Verify row counts per table match exactly between source and destination** before treating the migration as successful. Spot-check a handful of records by hand (particularly `users`/`sessions`, given the auth changes happening in the same phase).
6. **Cut over `DATABASE_URL`** (now env-driven per Section 2.1) to point at Postgres. Keep the SQLite file, untouched, as a cold backup for a defined burn-in period (recommend two weeks) before considering it disposable.
7. **This entire sequence happens in a dev/staging environment first.** I will not run any step of this against a database you're actively using without a separate, explicit go-ahead — flagging this again because it's the highest-risk item in the whole plan.

---

## 6. Rollback strategy

- **Git-level:** tag the current commit as `v1.0-baseline` before any Phase 1 work starts. All Phase 1 work happens on a feature branch (`phase1-foundation`) with small, reviewable commits — nothing merges to `main` until you've approved the diff. Reverting is a branch discard, not a code archaeology exercise.
- **Database-level:** every Alembic migration gets a working, tested `downgrade()`. Before applying any migration to an environment with data that matters, take a fresh backup (`pg_dump` once on Postgres; a straight file copy while on SQLite). CI verifies `alembic upgrade head` followed by `alembic downgrade -1` succeeds cleanly for every migration, so a broken downgrade never reaches `main`.
- **Auth-behavior changes:** where feasible, ship the riskier changes (CSRF enforcement, rate limiting) behind an environment variable that defaults to "log/warn only," then flip to "enforce" in a second, separate change once you've confirmed nothing legitimate is being blocked. This turns a potential full-lockout into a non-event.
- **Config cutover (env-based settings):** keep the old hardcoded defaults as the fallback values inside the new `Settings` class, so an incomplete `.env` doesn't crash the app on boot — it degrades to the previous (insecure but functional) behavior with a loud startup warning logged, rather than failing to start.

---

## 7. Testing strategy

**Backend (pytest, new — zero tests exist today):**
1. Auth: valid/invalid login, wrong-domain rejection, `must_set_password` gating, session cookie issuance and expiry, password hashing round-trip (this also serves as a regression guard for the `argon2-cffi` dependency fix).
2. CSRF: request without a valid token is rejected on every state-changing endpoint; a valid token is accepted.
3. Rate limiting: Nth request within the window is rejected; window reset behaves as expected.
4. RBAC: for each of the 4 roles, verify access/denial on every protected endpoint — this is the first real test coverage of `require_role()`.
5. **Regression test specifically for the data-scoping bug**: an Analyst assigned to Asset A, also assigned to Asset B in a different project, must not see Asset B's findings when querying with `asset_id=A`. This is the single most important test in Phase 1 — it's a direct regression guard for a confirmed confidentiality bug.
6. CWE/OWASP persistence: PATCH a finding with `cwe_id`/`owasp_category`, reload it, assert the values survive (regression guard for the dead-field bug).
7. Migration tests in CI: `alembic upgrade head` and `alembic downgrade -1` against a disposable Postgres instance (GitHub Actions service container) on every PR.

**Frontend (React Testing Library, new — zero tests exist today):**
1. Login form submits a JSON body (not query params) — direct regression test for the credentials-in-URL fix.
2. Sidebar shows/hides "User Management" correctly for Admin vs. non-Admin, using the corrected `/auth/me` role shape.
3. ProtectedRoute redirects unauthenticated users to `/login`.

**CI gate:** GitHub Actions runs backend lint + pytest, frontend lint + tests, and the Alembic up/down check on every pull request. Nothing merges to `main` on a red build.

**Manual verification checklist (until coverage is broader):** full login → bootstrap-admin → create-user → role-change → logout cycle in a browser; session-expiry behavior at the 30-minute mark; Postgres cutover verified against a staging copy of real-ish data before touching anything you use directly.

---

## 8. Suggested sequencing within Phase 1

Grouped so each step is independently mergeable and testable, ordered by dependency:

1. Housekeeping (Section 2.11) — zero risk, unblocks nothing but clears noise.
2. Env-based config (Section 2.1) — everything else reads config from here.
3. Data-scoping bug fix (Section 2.3) + its regression test — small, high-value, independent.
4. Role-shape fix (Section 2.4) — small, independent.
5. CWE/OWASP dead-field fix (Section 2.5) — needs Alembic to exist, so sequence after step 6's scaffolding.
6. Alembic scaffolding + baseline migration (Section 2.6, steps 1–3) — no Postgres cutover yet, just tooling.
7. Indexes, audit_log, timestamps, cwe/owasp columns as migrations on top of step 6.
8. Postgres migration execution (Section 5, steps 4–7) — the highest-risk step, done last and only in dev/staging first.
9. Auth hardening: login body fix → CSRF → rate limiting → hardcoded-admin removal, in that order (each is independently testable and CSRF/rate-limiting are easier to reason about once login itself is fixed).
10. Pagination/filtering at the API level.
11. Dockerfile + docker-compose + CI pipeline — can actually be pulled earlier and run in parallel with the above once step 2 (env config) lands, since CI needs env-driven config to run against a test database.

---

## Waiting for your approval before touching any file.

Confirm: (a) the Phase 1 scope in Section 0 is what you intended, (b) the sequencing in Section 8, and (c) whether you want the Postgres cutover included in this phase or deferred to a separate approval given it's the highest-risk step.
