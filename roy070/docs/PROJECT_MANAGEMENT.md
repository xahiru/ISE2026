# FINN project management record

## 1. Project objective

Deliver a maintainable online banking prototype for the Introduction to Software Engineering course. The work is managed as a sequence of reviewable increments, with each change committed separately and tested through the GitHub Actions workflow.

The project uses a scope boundary: internal synthetic banking only. External payments, regulatory processes and live financial services are explicitly excluded.

## 2. Work breakdown structure

| WBS | Work package | Main outputs | Completion evidence |
|---|---|---|---|
| 1.0 | Planning and requirements | Scope, stakeholders, FR/NFR, use cases | docs/REQUIREMENTS.md, docs/USE_CASES.md |
| 2.0 | Architecture and design | Component, data, sequence and activity models | docs/ARCHITECTURE.md, docs/UML_DIAGRAM_GUIDE.md |
| 3.0 | Repository setup | Course branch, source layout, naming, ignore rules | Git history and repository tree |
| 4.0 | Database foundation | PostgreSQL schema, constraints, migrations | migrations/, migration CI job |
| 5.0 | Authentication | Registration, Firebase verification, sessions and lockout | app/routers/auth.py, session tests |
| 6.0 | Banking domain | Accounts, beneficiaries, transfer service and ledger | app/routers/banking.py, app/services/ |
| 7.0 | Administrator domain | Approval, freeze controls, limits, audit and reconciliation | app/routers/admin.py, admin tests |
| 8.0 | Customer interface | Login, registration, verification, dashboard, transfer, profile, statements, KYC and administration | web-app/ |
| 9.0 | FINN PWA | Preserve and rebrand the PWA as the single client | web-app/, PWA CI job |
| 10.0 | Quality assurance | Unit, API, integration and build tests | tests/, GitHub Actions |
| 11.0 | Documentation | Requirements, architecture, project records, test plan and API notes | docs/ |
| 12.0 | Final check | Demo script and seed data | docs/DEMO_SCRIPT.md, scripts/seed_demo.py |

## 3. Schedule and dependencies

The schedule is expressed as relative work periods because the course submission date was not supplied. The order is dependency driven.

~~~mermaid
gantt
    title FINN development schedule
    dateFormat YYYY-MM-DD
    axisFormat %d %b
    section Planning
    Scope and requirements       :done, p1, 2026-12-01, 3d
    Architecture and data model  :done, p2, after p1, 3d
    section Core implementation
    PostgreSQL and migrations    :done, c1, after p2, 3d
    Authentication and sessions  :done, c2, after c1, 3d
    Banking and admin services   :done, c3, after c2, 5d
    FINN PWA                     :done, c4, after c3, 4d
    section Verification
    Automated tests and CI       :active, v1, after c4, 4d
    Security review and fixes    :v2, after v1, 3d
    section Final checks
    Engineering documentation :v3, after v2, 3d
    Demo rehearsal               :v4, after v3, 2d
~~~

The dates above are a planning baseline, not a claim that every item was finished on those exact dates. Current completion must be judged using commits, test runs and the implementation tree.

## 4. Milestones

| Milestone | Definition of done |
|---|---|
| M1 Scope approved | Requirements and use cases agree with the course task. |
| M2 Architecture accepted | PostgreSQL is the single application database and the service boundaries are documented. |
| M3 Core backend complete | Registration, verification, sessions, accounts, transfers and admin routes exist. |
| M4 Customer interface complete | Main customer and administrator tasks are usable through the FINN PWA. |
| M5 Quality baseline passed | PostgreSQL migration, backend tests and the FINN PWA build pass in CI. |
| M6 Code package complete | Application code, diagram guide, test matrix, project records and demo are committed. |
| M7 Viva rehearsal complete | Student can explain the transfer sequence, session security, ledger, risk policy and known limitations. |

## 5. Risk register

| Risk | Probability | Impact | Response | Owner |
|---|---|---|---|---|
| Firebase Spark email quota is reached | Medium | Medium | Keep the test volume low, provide resend guidance and distinguish email links from numeric OTP. | Developer |
| Email challenge expires before use | Medium | Medium | Persist the transfer verification requirement, expire challenges and invalidate replaced links. | Developer |
| Concurrent transfers race on one balance | Medium | High | Lock account rows in a stable order and commit debit, credit and ledger together. | Developer |
| Duplicate request moves money twice | Medium | High | Use a unique idempotency key and compare the first request payload. | Developer |
| Database migration diverges from model | Medium | High | Use Alembic migrations and run migration validation in CI. | Developer |
| Previous collaborative source is misattributed | Medium | High | Preserve contribution history and disclose retained code and AI assistance. | Student |
| PWA and API contracts drift | Medium | Medium | Maintain route documentation and test the customer workflows. | Developer |
| Secrets are committed | Low | High | Ignore environment and service-account files; check repository before submission. | Student |
| Demo is mistaken for a live bank | Medium | High | Use synthetic data and repeat the banking prototype boundary in the documentation and UI. | Student |
| Untested feature is described as complete | Medium | High | Tie completion claims to current CI output and a reproducible demonstration. | Student |

## 6. Quality management

Every implementation increment should be committed with a clear message. A commit should represent a coherent task, such as a feature, test, documentation update or correction. Do not create meaningless commits only to increase the count.

The GitHub Actions pipeline runs two independent checks:
1. PostgreSQL service, Alembic migration and Python tests.
2. FINN PWA dependency install and production build.

The test result is tied to a commit SHA. A green result for an earlier commit is not evidence that later changes pass.

## 7. Change control

A requirement or schema change should be reflected in the following places where applicable:
- Requirement and acceptance criteria.
- Pydantic request or response schema.
- SQLAlchemy model and Alembic migration.
- Service and router implementation.
- React client.
- Automated tests and test matrix.
- UML and technical documentation.

Do not edit an applied Alembic revision. Add a new migration instead.

## 8. Academic integrity and responsibility

The earlier public FINN repository contains work from multiple contributors. Retained source must be credited. AI-assisted coding and documentation must be disclosed. The student is responsible for understanding the final system and verifying each claim before submission. See docs/CONTRIBUTIONS.md and docs/AI_USAGE_LOG.md.
