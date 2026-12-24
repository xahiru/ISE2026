# FINN demonstration and viva runbook

## 1. Demonstration boundary

Use synthetic accounts and test identities only. FINN is an educational banking prototype. It must not be connected to real funds or used to store real financial data.

## 2. Local prerequisites

- Python 3.11 or later.
- Node.js 22 or later.
- Docker Desktop or Docker Engine with Compose.
- A Firebase project on the Spark plan with Email/Password and Email link sign-in enabled.
- A test email inbox controlled by the presenter for Firebase demonstrations.

## 3. Configure the environment

From the repository root:

1. Copy .env.example to .env.
2. Set SECRET_KEY to a random value of at least 32 characters.
3. Set SEED_ADMIN_PASSWORD and SEED_CUSTOMER_PASSWORD to unique demo-only passwords of at least 12 characters.
4. Set SEED_ADMIN_EMAIL, SEED_ALICE_EMAIL and SEED_BOB_EMAIL to email addresses controlled by the presenter if live Firebase sign-in will be shown.
5. Set FIREBASE_PROJECT_ID to the Firebase project ID.
6. Install Google Cloud CLI and run `gcloud init`, followed by `gcloud auth application-default login`. Remove any `GOOGLE_APPLICATION_CREDENTIALS` setting from `.env` and clear it from the current PowerShell session with `Remove-Item Env:GOOGLE_APPLICATION_CREDENTIALS -ErrorAction SilentlyContinue`. The Firebase Admin SDK uses ADC. Do not create or download a service-account key for local development.
7. Copy `web-app/.env.example` to `web-app/.env` and enter the Firebase web app values. Keep `VITE_API_BASE_URL` empty for the Vite `/api` proxy and `VITE_FINN_FRONTEND_URL=http://localhost:5174` for local development.
8. Add `localhost` to Firebase Authentication's authorized domains.
9. If you already have a `.env`, add `http://localhost:5174,http://127.0.0.1:5174` to its `CORS_ORIGINS` list.
10. For production on Google Cloud, attach a dedicated least-privileged service account to the runtime. For workloads outside Google Cloud, use Workload Identity Federation.

## 4. Start the application

~~~bash
docker compose up -d db
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m scripts.seed_demo
uvicorn app.main:app --reload
~~~

In a second terminal, start the FINN PWA:

~~~bash
cd web-app
npm install
npm run dev
~~~

Open http://localhost:5174. API documentation is available at http://localhost:8000/docs in development mode.

The Docker Compose API service can also apply migrations on startup. For the classroom demonstration, the explicit migration command makes the schema step visible.

## 5. Demo identities

The seed script reads the following configuration from .env:
- SEED_ADMIN_EMAIL and SEED_ADMIN_PASSWORD.
- SEED_ALICE_EMAIL and SEED_CUSTOMER_PASSWORD.
- SEED_BOB_EMAIL and SEED_CUSTOMER_PASSWORD.

Alice has two synthetic accounts. Bob has one synthetic account. The seed script also creates synthetic opening ledger entries and 15 internal transfer records. It prints the synthetic demo account numbers: Alice savings `622200000000000001`, Alice current `622200000000000002`, and Bob savings `622200000000000003`. These numbers are for local demonstration only. The exact email addresses are configurable.

## 6. Suggested demonstration sequence

**Part A: Customer onboarding**
1. Open the registration route.
2. Register a new customer using a test email inbox.
3. Explain why the user is created as pending.
4. Open the Firebase email link and finish email verification.
5. Explain that email ownership and administrator approval are separate controls.

**Part B: Administrator approval**
1. Sign in as the configured administrator.
2. Open the registration queue.
3. Approve the verified test customer.
4. Show that FINN creates an active account and records the action in the audit log.

**Part C: Customer dashboard**
1. Sign in as the approved customer.
2. Show masked account numbers and balances.
3. Open transaction history.
4. Download the CSV statement.

**Part D: Internal transfer**
1. Prepare a small transfer below the configured email-verification threshold.
2. Show the pending state and then the completed receipt.
3. Prepare a transfer at or above the threshold, or one that crosses the projected daily threshold.
4. Show the Firebase email link and complete verification.
5. Show the transfer receipt and updated balances.
6. Explain idempotency, row locks, atomic commit and ledger entries.

**Part E: Administrator controls**
1. Freeze an account and show that it cannot participate in a transfer.
2. Unfreeze it.
3. Inspect the banking limits.
4. Run audit-chain verification and account-to-ledger reconciliation.

## 7. Statement analysis and recurring charges

1. Sign in as Alice and open the Bills page in the PWA.
2. Upload a UTF 8 CSV or TXT statement smaller than 5 MiB. Use synthetic data only.
3. Use column headings such as `date,description,amount,currency`, or `date,description,debit,credit,currency`.
4. Show the generated `BILL-XXXX` reference, income and spending totals, category summary and weekly, monthly or annual CSV report.
5. If multiple currencies are uploaded, request an aggregate without a currency and show the 409 response. Then choose one currency and explain why FINN never adds unlike currencies together.
6. If a statement omits currency, show that FINN labels its configured default currency as an assumption in the audit.
7. Upload the exact same file again and show that FINN returns the existing reference without inserting a second copy.
8. Open Subscriptions and explain the recurring charge heuristic. It uses repeated outgoing transactions, normalized merchant descriptions, payment intervals and amount variation.
9. Explain that the estimate is not proof of a live subscription and cannot cancel a merchant's contract.

Example statement for a disposable demo file:

~~~csv
date,description,amount,currency
2026-01-01,Salary,3000.00,CNY
2026-01-03,Netflix subscription,-15.99,CNY
2026-02-03,Netflix subscription,-15.99,CNY
2026-03-03,Netflix subscription,-15.99,CNY
2026-03-05,Groceries,-120.50,CNY
~~~

## 8. Local read only FINN AI demonstration

The assistant is optional. To demonstrate it with a local model:

1. Open LM Studio and download a chat model suitable for the available memory.
2. Load the model.
3. Open the Developer tab and start the local server. The default OpenAI compatible base URL is `http://127.0.0.1:1234/v1`.
4. Open `http://127.0.0.1:1234/v1/models` in a browser or query it from PowerShell. Copy the exact model `id`.
5. Add `AI_BASE_URL=http://127.0.0.1:1234/v1` and `AI_MODEL=the exact model id` to the root `.env`. Leave `AI_API_KEY` blank unless authentication was explicitly enabled in LM Studio.
6. Restart the FastAPI backend. Open the FINN PWA, select FINN AI and wait for the local model status to report available.
7. Ask: "Summarize my current account balances. Keep different currencies separate."
8. Ask: "Summarize my recent spending using only the transactions shown."
9. Ask: "Which outgoing payments may be recurring in my uploaded statement data? Explain that these are estimates."
10. Show that the assistant screen has no transfer or payment approval controls.

If the API is running in Docker, use `http://host.docker.internal:1234/v1` only when that host alias is supported. Otherwise run the API directly on the host. Keep the model server bound to the local computer for the classroom demonstration.

The assistant is read only. It cannot transfer money, approve payments, add beneficiaries or cancel subscriptions. It receives only the signed in customer's masked account information, recent ledger entries and recent uploaded statement rows. Live model behavior must be tested with the actual downloaded model. CI mocks the model provider and cannot prove its answer quality.

## 9. Viva topics to prepare

1. Why is PostgreSQL used instead of SQLite?
2. Why is Decimal used for money?
3. How does the transfer service avoid partial debit and credit?
4. What does SELECT FOR UPDATE prevent?
5. How does an idempotency key work?
6. What does Firebase verify, and what does the FINN challenge verify?
7. Why is email-link authentication not called a six-digit OTP?
8. How is a session token protected in the browser?
9. How can an administrator freeze an account?
10. What is the difference between a ledger and a current balance?
11. How does the audit hash chain work?
12. What security and regulatory work would be required before a real bank deployment?

## 10. Before submitting

- Run the current GitHub Actions workflow and confirm every job passes on the final commit.
- Run the live Firebase email-link demonstration with a controlled inbox.
- Check the final branch contains the application code, tests, UML guide and project documentation.
- Confirm .env, Firebase credential files, local databases and real customer data are not committed.
- Be prepared to explain and modify the submitted code without relying on the AI assistant.
