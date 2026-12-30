# FINN progressive web app

This PWA keeps the original FINN visual design and navigation from the base repository. Its core banking screens now use the current FastAPI and PostgreSQL backend rather than the old bearer token and demo banking feed.

## Integrated features

- Original responsive FINN shell, dark and light themes, mobile navigation and PWA assets.
- Sign in and registration using the current FINN backend.
- Server side HttpOnly session cookie. The PWA does not store the session secret in localStorage.
- Account balances and masked account details from PostgreSQL.
- Transaction history aggregated across the signed in customer's accounts.
- Internal account transfers with idempotency keys and server side risk checks.
- Firebase email link verification for transfers that require step up verification.
- Beneficiary creation with Firebase email link verification, listing and removal.
- Account notifications and mark as read.
- Upload UTF 8 CSV or TXT statements up to 5 MiB. Statement rows are normalized and stored in PostgreSQL under the signed in customer.
- Private `BILL-XXXX` statement references, income and spending totals, category summaries, duplicate file detection, anomaly summaries and CSV report export.
- Recurring payment estimates based on repeated merchant descriptions, payment intervals and amount consistency.
- Optional read only FINN AI using a configured local LM Studio model. The assistant can summarize the signed in customer's account, ledger and uploaded statement data. It cannot call banking actions.
- Account access is checked by the backend on every protected request.

## Local setup

Run PostgreSQL and the FastAPI backend using the root project instructions. For local Firebase Admin verification, authenticate with Application Default Credentials:

```powershell
gcloud init
gcloud auth application-default login
```

Leave `GOOGLE_APPLICATION_CREDENTIALS` unset for local development. Configure the Firebase web app in `web-app/.env`, starting from `web-app/.env.example`.

Copy this file to `.env` if you need to override the PWA defaults:

```env
VITE_API_BASE_URL=
VITE_FINN_FRONTEND_URL=http://localhost:5174
```

An empty API base uses the Vite proxy. The PWA runs on port 5174.

Start the PWA:

```bash
cd web-app
npm install
npm run dev
```

Open http://localhost:5174.

The local seed script prints three synthetic account numbers for transfer testing: Alice savings ends in `0001`, Alice current ends in `0002`, and Bob savings ends in `0003`. Use the full numbers printed by `python -m scripts.seed_demo`. The fixed demo numbers are `622200000000000001`, `622200000000000002` and `622200000000000003`.

## Optional local FINN AI

FINN AI is disabled by default. It does not fall back to a hosted model. To enable it:

1. Install and open LM Studio.
2. Download and load a chat model that fits the computer's memory.
3. Open LM Studio Developer and start the local server.
4. Check the model identifier at `http://127.0.0.1:1234/v1/models`. Copy the exact `id` value.
5. Add these settings to the root `.env` file:

```env
AI_BASE_URL=http://127.0.0.1:1234/v1
AI_MODEL=PASTE_THE_MODEL_ID_HERE
AI_API_KEY=
AI_TIMEOUT_SECONDS=60
AI_MAX_OUTPUT_TOKENS=700
```

6. Restart the FastAPI backend and refresh the PWA.
7. Open FINN AI. Its status card reports whether the local server is reachable and whether the configured model ID is available.

When the API itself runs inside Docker, use `http://host.docker.internal:1234/v1` if that host alias works in the local Docker setup. Otherwise run the API directly on the host during the demonstration and use `127.0.0.1`.

The backend rejects non local AI_BASE_URL hosts. The assistant receives only the signed in customer's masked account summary, recent posted ledger entries and recent uploaded statement rows. Descriptions and memos are treated as untrusted data. The model has no tools or credentials. It cannot move money or change account state. Conversation history is stored in PostgreSQL and every read is scoped to its owner.

## Statement analysis

Open Bills and upload a UTF 8 CSV or TXT file no larger than 5 MiB. The file is parsed in memory. FINN stores normalized transaction rows in PostgreSQL, scoped to the signed in user. The raw uploaded file is not retained. Required columns are a date, a transaction description, and either an amount column or both debit and credit columns. An optional currency column is supported. Dates that cannot be interpreted safely, mixed currency files and amounts with more than two decimal places are rejected rather than guessed.

A successful import receives a private reference such as `BILL-7K2M`. The Bills page shows income, spending, net cash flow, category totals, possible recurring charges and a CSV report with weekly, monthly and annual date filters. Currency values are not mixed in aggregate summaries. When multiple currencies have been imported, the API requires an explicit currency selection. The Subscriptions page estimates recurring costs from repeated outgoing transactions. These estimates are heuristics, not proof of a live subscription contract. FINN cannot cancel a merchant subscription or direct debit based on a statement upload.

The current import audit is a basic parse and completeness summary. It is not the full document container and tampering audit from the earlier FINN repository. PDF, image, Excel and OCR import are not enabled in this PostgreSQL course edition.

## Banking operation flow

For a low risk transfer, the PWA prepares and confirms the transfer directly through the FINN API. For a transfer requiring additional verification, the PWA opens its own `/verify-operation` page, sends a Firebase email sign in link, verifies the returned Firebase ID token with the backend, and completes the single-use FINN operation challenge before returning to the payment flow.

Beneficiary creation uses the same step up verification flow. The challenge is tied to the current user, operation type and destination, has a short expiry and can only be consumed once.

## Features retained from the original product

The original FINN visual design and navigation pattern are retained. Bills and Subscriptions use the PostgreSQL statement analysis API. FINN AI is available when a local model is configured. It can explain the signed in customer's own balances, ledger entries and uploaded statement rows. It does not initiate transfers, approve transactions, add recipients or cancel subscriptions. The active PWA features are accounts, activity, transfers, beneficiaries, notifications, profile editing, statement analysis, recurring charge estimates and read only local AI.

## Security boundary

FINN is an academic banking prototype. Account transfers update synthetic balances and ledger entries inside the FINN PostgreSQL database. They do not move money through real banks or payment networks. Use test identities and synthetic data only.

Never store Firebase credentials, service account private keys, database passwords or production secrets in this folder or in the browser. The backend uses Application Default Credentials. See the root `README.md` and `docs/SECURITY.md` for the complete setup and credential model.
