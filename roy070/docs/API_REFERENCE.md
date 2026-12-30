# FINN API reference

Base URL in local development: http://localhost:8000

The API uses JSON for requests and responses, except CSV statement downloads. Browser authentication uses an HttpOnly cookie named finn_session. The server also accepts a bearer token for controlled API testing. Customer routes require an active customer session. Administrator routes require the administrator role.

## Authentication

| Method | Route | Purpose | Access |
|---|---|---|---|
| POST | /api/auth/register | Register a pending customer | Public |
| POST | /api/auth/verify-email | Verify the registered email using a Firebase ID token | Public |
| POST | /api/auth/login | Sign in and issue a session cookie | Public |
| POST | /api/auth/logout | Revoke the current session and clear cookie | Session |
| GET | /api/auth/me | Read the current customer profile | Session |
| PUT | /api/auth/me | Update name and phone | Session |
| POST | /api/auth/change-password | Change password and revoke sessions | Session |

## Email verification

| Method | Route | Purpose | Access |
|---|---|---|---|
| POST | /api/verification/complete | Complete a transfer or beneficiary operation using a Firebase ID token and FINN challenge | Firebase token plus challenge |

The native Firebase email-link flow is not a six-digit numeric email OTP. The backend checks the signed Firebase identity and a separate FINN challenge bound to the customer, target and purpose.

## Customer banking

| Method | Route | Purpose |
|---|---|---|
| GET | /api/accounts | List the current customer's accounts |
| GET | /api/accounts/{account_id} | Read one owned account |
| GET | /api/accounts/{account_id}/transactions | Paginated transaction history, date and amount filters, search |
| GET | /api/accounts/{account_id}/statement.csv | Download an owned account statement |
| GET | /api/beneficiaries | List saved beneficiaries |
| POST | /api/beneficiaries/prepare | Prepare an email-verified beneficiary addition |
| POST | /api/beneficiaries/confirm | Confirm a beneficiary using a FINN challenge |
| PUT | /api/beneficiaries/{beneficiary_id} | Rename an owned beneficiary |
| DELETE | /api/beneficiaries/{beneficiary_id} | Remove an owned beneficiary |
| POST | /api/transfers/prepare | Validate and prepare an internal transfer |
| POST | /api/transfers/{transfer_id}/confirm | Complete a transfer that does not require email proof, or confirm with valid challenge data |
| GET | /api/transfers/{transfer_id} | Read an owned transfer |
| GET | /api/notifications | List current customer's notifications |
| POST | /api/notifications/{notification_id}/read | Mark an owned notification as read |

## Uploaded statement analysis

All routes below require an active customer session. Uploads accept UTF 8 CSV or TXT only, up to 5 MiB. Required columns are date, description and amount, or date, description, debit and credit. The optional currency column must be consistent throughout one file. Statement reads are scoped to the signed in user.

| Method | Route | Purpose |
|---|---|---|
| POST | /api/billflow/import | Import and normalize a CSV or TXT statement |
| GET | /api/billflow/bills | List the current user's uploaded statement references |
| GET | /api/billflow/bills/{bill_code} | Read one owned statement and its analysis |
| GET | /api/billflow/bills/{bill_code}/audit | Read the basic import audit summary |
| GET | /api/billflow/bills/{bill_code}/report | Download an owned statement report as CSV or read JSON |
| GET | /api/billflow/transactions | List statement transactions with optional category, limit and offset |
| GET | /api/billflow/overview | Read aggregate income, spending, category, monthly and recurring summaries. Pass currency when the customer has statements in multiple currencies. |
| GET | /api/billflow/summary | Read statement totals, categories and monthly summaries. Pass currency when the customer has statements in multiple currencies. |
| POST | /api/billflow/categorize | Reapply the local keyword category rules |
| POST | /api/billflow/anomalies | Detect exact duplicate rows, large outliers and recurring groups |

The `weekly`, `monthly` and `annual` report period options filter rows relative to the latest statement date. Aggregate overview and summary requests return HTTP 409 when a customer has imported more than one currency and does not specify `currency`. This prevents adding unlike currencies together. A bill code is a short reference scoped to one customer. An identical file hash uploaded again by the same customer returns the original reference and does not insert duplicate rows. The import audit is currently a basic CSV parsing and completeness summary, not a full forensic document audit. PDF, XLSX, image and OCR inputs are not supported in this version.

## Administration

| Method | Route | Purpose |
|---|---|---|
| GET | /api/admin/registrations | List pending registrations |
| POST | /api/admin/registrations/{user_id}/approve | Approve a verified registration and create an account |
| POST | /api/admin/registrations/{user_id}/reject | Reject a pending registration |
| GET | /api/admin/customers | List customer status and account counts |
| GET | /api/admin/accounts | List masked account details |
| POST | /api/admin/accounts/{account_id}/freeze | Freeze an account |
| POST | /api/admin/accounts/{account_id}/unfreeze | Unfreeze an account |
| GET | /api/admin/limits | Read system limits |
| PUT | /api/admin/limits | Update per-transaction, daily and verification limits |
| GET | /api/admin/audit | Read recent audit events |
| GET | /api/admin/audit/verify | Verify the audit hash chain |
| GET | /api/admin/reconciliation | Compare account balances with ledger totals |

## Read only local assistant

All assistant routes require an active customer session. There is no public model endpoint and the API does not expose tools for banking actions.

| Method | Route | Purpose |
|---|---|---|
| GET | /api/assistant/status | Check whether the configured local model server is reachable and the selected model ID is available |
| POST | /api/assistant/chat | Ask a read only question about the current customer's accounts and recent statement data |
| GET | /api/assistant/conversations/{conversation_id} | Read the current customer's own saved assistant conversation |

The chat request contains `message` and an optional `conversation_id`. The response contains `conversation_id`, `message`, `read_only` and `actions_performed`. The assistant has no transfer, approval, beneficiary or subscription cancellation tools. Conversation reads are scoped to the authenticated customer. Requests are limited to 15 per customer per minute, each message is limited to 4,000 characters, conversation history sent to the model is limited to 12 messages, and the conversation history endpoint returns the most recent 50 messages.

The model server is optional and local only. Configure `AI_BASE_URL` and `AI_MODEL` in the root environment file. If those values are blank, the status endpoint reports that the assistant is not configured and chat requests return HTTP 503. The API rejects remote AI_BASE_URL hosts.

## System

| Method | Route | Purpose |
|---|---|---|
| GET | / | API identification response |
| GET | /health | PostgreSQL connectivity readiness |

## API error conventions

The API uses standard HTTP status codes:
- 400 for malformed or invalid operation challenges.
- 401 for missing, invalid or expired sessions.
- 403 for authorization, unverified email or missing required verification.
- 404 for resources that do not exist or are not visible to the current customer.
- 409 for state conflicts, duplicate keys or duplicate beneficiaries.
- 410 for expired operation challenges.
- 422 for request validation failures.
- 429 for throttling or excess challenge attempts.
- 423 for a temporarily locked customer account.

Never rely on frontend validation alone. The backend is the authority for ownership, limits, state and transfer completion.