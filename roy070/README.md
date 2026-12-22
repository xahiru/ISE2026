# FINN: Online Banking System

FINN is an educational online banking system adapted from the earlier FINN repository into a smaller, testable banking application for the Introduction to Software Engineering final project.

> **Safety boundary:** FINN is a software engineering prototype. It is not a licensed bank, payment institution, or production banking service. Use synthetic users, accounts, and balances only. Never connect it to real funds or real customer data.

## Project goals

- Customer registration with administrator approval.
- Firebase Authentication email-link verification for email ownership and sensitive-operation confirmation.
- Password login with account lockout and revocable server-side sessions.
- Customer account and balance views.
- Internal transfers with risk checks, idempotency, atomic database updates, and ledger entries.
- Beneficiary management, transaction history, CSV statement analysis, recurring payment detection, administrative controls, audit trail, and reconciliation.
- PostgreSQL as the sole application database.

## Technology

- Python 3.11+, FastAPI, Pydantic, SQLAlchemy 2, Alembic, psycopg 3.
- PostgreSQL 16.
- React 18, Vite, React Router.
- Firebase Authentication email-link flow.
- Pytest, pytest-cov, Ruff, Black.

## Repository layout

- `app/`: FastAPI application, domain services, repositories and database models.
- `web-app/`: the FINN progressive web app — the single client for customer and administrator workflows: accounts, activity, transfers, beneficiaries, notifications, statements, KYC, administration and the read-only assistant.
- `migrations/`: Alembic database migrations.
- `tests/`: automated backend tests.
- `docs/`: requirements, architecture, decisions, test plan and project records.
- `scripts/`: database bootstrap, demo seed and verification helpers.

## Engineering documentation

- docs/REQUIREMENTS.md: functional and non-functional requirements with traceability.
- docs/USE_CASES.md: actors, use cases, user stories and acceptance criteria.
- docs/ARCHITECTURE.md: system architecture, data model and transfer sequence.
- docs/UML_DIAGRAM_GUIDE.md: UML and activity diagram specifications.
- docs/PROJECT_MANAGEMENT.md: work breakdown, schedule, milestones and risks.
- docs/TEST_PLAN.md: test strategy and acceptance matrix.
- docs/TEST_RESULTS.md: automated result tied to a specific commit SHA.
- docs/API_REFERENCE.md: implemented REST API routes.
- docs/DEMO_SCRIPT.md: setup, demonstration steps and viva topics.
- docs/SECURITY.md: implemented controls and remaining production blockers.
- docs/CONTRIBUTIONS.md and docs/AI_USAGE_LOG.md: prior-work and AI assistance disclosure.

## Submission deliverables

The final submission artifacts are in `deliverables/`:

- `deliverables/FINN_Project_Report.pdf` — 33-page LaTeX report
- `deliverables/FINN_Project_Presentation.pptx` — 16 main slides and 2 hidden backups

## Local development

1. Install Docker Desktop or Docker Engine with Compose.
2. Copy `.env.example` to `.env`. Set a long random `SECRET_KEY` and Firebase project settings.
3. Start PostgreSQL with `docker compose up -d db`.
4. Create a Python 3.11 virtual environment and install `requirements.txt`.
5. Run `alembic upgrade head`.
6. Set `SEED_ADMIN_EMAIL`, `SEED_ALICE_EMAIL`, `SEED_BOB_EMAIL`, `SEED_ADMIN_PASSWORD` and `SEED_CUSTOMER_PASSWORD` in `.env`. Use valid email addresses you control if you plan to demonstrate Firebase verification, and unique demo-only passwords of at least 12 characters.
7. Run `python -m scripts.seed_demo` to insert synthetic demo data.
8. Start the API with `uvicorn app.main:app --reload`.
9. In another terminal, run `cd web-app && npm install && npm run dev` (FINN PWA on port 5174). Ensure `http://localhost:5174` and `http://127.0.0.1:5174` are in `CORS_ORIGINS`; `.env.example` already includes them.

API documentation is available at `http://localhost:8000/docs`. Run tests with `pytest`.

**Test database warning:** `pytest` truncates every banking table before each test. Run it only against a dedicated PostgreSQL test database, never against the database in your demo `.env`.

## Firebase setup

Create a Firebase project and enable Authentication > Email/Password > Email link (passwordless sign-in). Add `localhost` to Authentication > Settings > Authorized domains. Configure the web app values in `web-app/.env`.

**Backend credentials use Application Default Credentials (ADC), not a downloaded service-account key by default.** On a developer workstation, install the Google Cloud CLI, run `gcloud init`, then run `gcloud auth application-default login`. Remove any existing `GOOGLE_APPLICATION_CREDENTIALS` line from `.env` and clear that environment variable in the terminal. The Firebase Admin SDK uses ADC through `credentials.ApplicationDefault()`.

For production on Google Cloud, attach a dedicated, least-privileged service account to the runtime (for example, Cloud Run) and leave `GOOGLE_APPLICATION_CREDENTIALS` unset so ADC uses the metadata server. For workloads outside Google Cloud, prefer Workload Identity Federation and configure ADC with its external-account credential configuration. Do not create or store user-managed service-account private keys unless a documented constraint makes federation impossible. Never store these credentials in PostgreSQL or in the repository.

The native Firebase email-link feature is not a six-digit numeric email OTP. The backend adds an operation-specific, expiring, single-use challenge and verifies the Firebase ID token before confirming the operation. Firebase email sending quotas and usage limits make this appropriate for a controlled demonstration, not high-volume banking.

Local development authentication commands:

```powershell
gcloud init
gcloud auth application-default login
```

Run the backend directly on the host when using local ADC. The containerized API service is intended for deployments where the runtime provides its own workload identity, or where a supported ADC configuration is deliberately mounted.

## Optional local FINN AI assistant

The PWA includes an optional read only finance assistant. It uses an OpenAI compatible local model server such as LM Studio. No model provider is contacted when the AI settings are blank. Configure it only after loading a local model and starting the LM Studio server.

1. Start LM Studio and load a local model suitable for chat.
2. Open the Developer tab and start the local server.
3. Check the available model identifiers at `http://127.0.0.1:1234/v1/models`. Copy the exact `id` of the loaded model.
4. Add the following to the root `.env` file:

```env
AI_BASE_URL=http://127.0.0.1:1234/v1
AI_MODEL=PASTE_THE_MODEL_ID_HERE
AI_API_KEY=
AI_TIMEOUT_SECONDS=60
AI_MAX_OUTPUT_TOKENS=700
```

5. Restart the FastAPI process.
6. Open FINN PWA on port 5174 and select FINN AI. The page checks that the local server is reachable and that the configured model ID is available.

When the FastAPI service is running inside Docker Compose, the model server runs on the host computer. In that case, use `AI_BASE_URL=http://host.docker.internal:1234/v1` if the local Docker environment supports that host alias. Configure the model server to accept only the local development connections needed for this demonstration.

The backend accepts only local hostnames for AI_BASE_URL. Remote model providers are not enabled in this course edition. Customer context is limited to the signed in user's masked accounts, recent ledger entries and uploaded statement rows. Conversation messages are stored under that user's account in PostgreSQL. The model has no function calling, database credentials or banking action tools. It cannot transfer funds, approve payments, add beneficiaries or cancel subscriptions. Do not use real financial data.

## Production-readiness boundary

The codebase is designed to demonstrate sound application controls, including server-side authorization, PostgreSQL transactions, decimal money arithmetic, idempotency, audit records, rate limits, session revocation, and tests. That does not make it suitable for real banking. A real deployment would additionally require independent security review, threat modelling, penetration testing, operational monitoring, backups and restore drills, key management, compliant identity checks, regulatory approvals, a payment/banking partner, and appropriate contractual and legal review.

No production secrets, service-account JSON files, personal data, or real customer data belong in Git.

## Prior-work and AI disclosure

This repository is a course edition informed by the earlier public FINN repository. Existing design ideas were reviewed and selected components are being rewritten for the course scope. The earlier repository contains commits by multiple contributors. Do not represent their work as sole-authored work. See `docs/CONTRIBUTIONS.md` and `docs/AI_USAGE_LOG.md`. Update those records to reflect actual changes and instructor guidance. AI assistance is disclosed in `docs/AI_USAGE_LOG.md`, and the student must understand and verify all submitted work.

## Status

The FINN PWA uses the FastAPI and PostgreSQL banking backend for its integrated banking flows. The original PWA design is preserved. Its Bills and Subscriptions pages use the PostgreSQL statement analysis API. FINN AI is restored as an optional read only assistant using a local LM Studio model. It can summarize the signed in customer's own account and statement data, but it has no transfer, approval or cancellation tools. It remains unavailable until a local model is configured. See `web-app/README.md` for setup and feature boundaries. The course edition must not be described as production certified or suitable for real customer funds.
