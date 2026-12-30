# Electric Bicycle Rental Management System (EBRMS)

Student project workspace for `alm042`.

## Workspace layout

- Git repository root: `D:\projects\alm042\ISE2026`
- Project workspace: `D:\projects\alm042\ISE2026\alm042`
- Working branch: `alm042`

All project files (documentation, backend and frontend source code, database scripts, tests, reports, and configuration) belong inside this `alm042` folder. Do not create project files in the repository root and do not touch other students' folders.

## Project summary

EBRMS is a web application for renting electric bicycles. Customers can register, find available bicycles, start and end rentals, view rental/payment history, and manage their profile. Administrators manage users, bicycles, stations, rentals, payments, maintenance, and dashboard information. Maintenance staff view assigned tasks, report problems, update task status, and view maintenance history.

## Technical stack

- Frontend: HTML5, CSS3, vanilla JavaScript
- Backend: Java 21, Spring Boot 3.5.x, Maven, Spring Web, Spring Data JPA, Spring Security, JWT, Bean Validation, Swagger/OpenAPI
- Database: MySQL 8.4 LTS, `ebike_rental`, `jdbc:mysql://127.0.0.1:3306/ebike_rental`
- API: REST with JSON

## Running locally

From PowerShell in `D:\projects\alm042\ISE2026\alm042`:

```powershell
$env:DB_USERNAME = "ebike_app"
$env:DB_PASSWORD = "<your local MySQL password>"
$env:ADMIN_USERNAME = "admin"
$env:ADMIN_PASSWORD = "<your chosen administrator password>"
$env:ADMIN_EMAIL = "admin@example.com"
$env:JWT_SECRET = "<a random value of at least 32 characters>"
mvn spring-boot:run
```

On the first run, the application initializes the schema from `src/main/resources/schema.sql`, creates the administrator from the `ADMIN_*` variables, and seeds the default pricing configuration. The administrator is not created again if that username already exists. If `JWT_SECRET` is omitted, an ephemeral development key is used and tokens become invalid after restart.

Build and test:

```powershell
mvn test
mvn package
java -jar target\ebrms-0.0.1-SNAPSHOT.jar
```

Endpoints:

- Health: `http://localhost:8080/api/health`
- OpenAPI JSON: `http://localhost:8080/v3/api-docs`
- Swagger UI: `http://localhost:8080/swagger-ui.html`
- Authentication: `POST /api/auth/register`, `POST /api/auth/login`

Never commit database passwords, administrator passwords, or JWT secrets. Supply them through environment variables or an untracked local configuration file.

## Frontend pages

The frontend is served by Spring Boot from `src/main/resources/static`:

- `/` or `/index.html` — shared login and customer registration.
- `/customer.html` — customer dashboard, bicycle search, simulated QR unlock, rentals, returns, payments, and profile.
- `/admin.html` — administrator dashboard for users, bicycles, stations, rentals, payments, pricing, and maintenance.
- `/staff.html` — maintenance dashboard for assigned tasks, problem reports, history, and profile.

The pages use HTML5, CSS3, and vanilla JavaScript with JWT authentication against the REST API. QR unlocking and payment are simulated in the UI and backend.

## Testing

```powershell
$env:DB_PASSWORD = "<your MySQL password>"
mvn test
```

The suite contains unit/slice tests and MySQL integration tests. Integration tests use dedicated `phase5_*` tables through a test-only naming strategy, so they do not modify the main application data. They are guarded by `DB_PASSWORD` and run when it is supplied. See `docs/07_TEST_REPORT.md` for the Phase 5 results.

## Documentation

Detailed project rules and workflows are in `docs/`:

- `00_PROJECT_OVERVIEW.md` — product scope, roles, business rules, technical decisions
- `01_ENVIRONMENT_READINESS.md` — environment audit procedure
- `02_PHASES_AND_TASKS.md` — phase plan and checklist
- `03_OPENCODE_START_PROMPT.md` — Phase 0 start prompt (historical)
- `04_GITHUB_WORKFLOW.md` — Git and commit handoff rules
- `05_REQUIREMENTS_AND_DESIGN.md` — requirements, roles, use cases, database design, API contracts
- `06_UML_DIAGRAMS.md` — use case, ER, activity, and sequence diagrams (draft for student review)
- `07_TEST_REPORT.md` — Phase 5 automated and manual test report

## Secrets

Database credentials are stored outside the repository at `C:\Users\pc\.ebike\mysql-credentials.txt`. Use environment variables or an untracked local configuration file. Never commit passwords, tokens, or credentials.

## Git policy

Development is local. Local commits are allowed, but do not push to GitHub until the entire project is complete, reviewed, and final submission is explicitly authorized. Never push to `upstream` and never force-push.

## Status

Phase 0 (environment readiness) is complete.

Phase 1 (Spring Boot project foundation) is complete and verified: the application builds, starts on port 8080, connects to MySQL, and serves `GET /api/health` with status `UP`. Swagger UI is available at `/swagger-ui.html`.

Phase 2 (requirements and system design) is complete. The proportional pricing rule (Option A) is confirmed, and administrator pricing management, pricing history, and per-rental pricing snapshots are documented. Requirements, database design, API contracts, and UML diagrams are in `docs/05_REQUIREMENTS_AND_DESIGN.md` and `docs/06_UML_DIAGRAMS.md`.

Phase 3 (database and backend core) is implemented and verified: MySQL schema initialization, JWT authentication, role-based authorization, user/station/bicycle/rental/payment/maintenance/pricing/dashboard APIs, Bean Validation, consistent JSON errors, and OpenAPI documentation. The automated suite passes, and a real MySQL end-to-end run verified administrator bootstrap, customer rental and return with payment, maintenance workflow, pricing, and authorization.

Phase 4 (frontend and integration) is complete: green-and-white role-specific dashboards with a left sidebar, REST API integration, simulated QR unlock, simulated payment, and the full customer/admin/maintenance workflows. Automated API, static-page, JavaScript-syntax, and HTML/JS consistency checks passed. The user confirmed manual browser testing of the main workflows.

Phase 5 (integration, testing, and hardening) is complete. All 25 automated tests pass against MySQL 8.4.9, including concurrent rental prevention, concurrent pricing activation, pricing snapshots, authorization, maintenance workflow, transaction rollback, and error handling. Concurrent pricing activation exposed an InnoDB deadlock on the non-unique `active` index; the implementation now locks the unique `active_marker` index and the regression test passes. The user confirmed manual browser testing. Phase 6 (report, UML, and presentation) has not started.

### Verification status

- **Automated by the development assistant:** 25 backend tests (17 unit/slice and 8 MySQL integration), JavaScript syntax checks, HTML/JS consistency checks, packaged static pages, API endpoints, concurrent rental/pricing tests, authentication/authorization, maintenance, rollback, and error handling.
- **Manual by the user:** browser testing of the main application workflows, confirmed by the user. No additional browser-test details are recorded.
