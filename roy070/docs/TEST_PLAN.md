# FINN test plan and acceptance matrix

## 1. Test objectives

The purpose of testing is to check the functional requirements, security boundaries, database consistency and build reproducibility of the FINN course edition. Banking behavior must be tested against PostgreSQL. SQLite is rejected by application configuration and is not a substitute for PostgreSQL row locking or transaction behavior.

## 2. Test levels

| Test level | Scope | Tool or method |
|---|---|---|
| Schema and configuration | Pydantic inputs, currency and database settings | Pytest |
| Unit | Password helpers, token hashing, risk policy and audit digest | Pytest |
| API integration | Login, account ownership, registration, transfer and admin routes | FastAPI TestClient with PostgreSQL |
| Database integration | Alembic, PostgreSQL constraints, atomic transfers and ledger integrity | PostgreSQL 16 service in GitHub Actions |
| FINN PWA build | React dependency installation and production bundle | npm and Vite |
| Acceptance demonstration | Real Firebase email-link flow, customer tasks and admin review | Manual demonstration using synthetic data |

## 3. Test environment

- PostgreSQL 16.
- Python 3.11 or later.
- FastAPI TestClient.
- Pytest and pytest-cov.
- React 18 and Vite.
- Firebase Authentication email-link provider for manual verification.
- Synthetic customers and account records only.

The automated integration fixture creates users and accounts in PostgreSQL. Tests patch Firebase token verification only where an end-to-end Firebase test would require a real Firebase project. Firebase signature verification itself is not replaced in the application.

## 4. Entry and exit conditions

**Entry conditions:** the required environment variables are available, PostgreSQL is reachable, the current Alembic migration can be applied and the source branch is the commit under test.

**Exit conditions:** all required automated tests pass, both CI jobs pass on the final commit, the migration succeeds from an empty database, the FINN PWA builds, and the manual Firebase demonstration is completed before claiming the email-link integration has been verified against a live Firebase project.

## 5. Test case catalogue

The catalogue has more than fifty cases. The automated test files are listed in the final column. A manual case must be recorded as passed only after it is actually demonstrated.

| ID | Area | Test scenario | Expected result | Verification |
|---|---|---|---|---|
| ENV-01 | Configuration | Configure a SQLite URL | Configuration is rejected | Automated |
| ENV-02 | Configuration | Configure a PostgreSQL URL | Configuration is accepted | Automated |
| ENV-03 | Configuration | Use a development secret in production mode | Configuration is rejected | Automated |
| ENV-04 | Configuration | Use an unknown currency format | Configuration is rejected | Manual or add test |
| AUTH-01 | Registration | Submit a valid customer registration | Pending user is created | Automated API |
| AUTH-02 | Registration | Submit an already registered email | Conflict is returned | Manual or add test |
| AUTH-03 | Registration | Submit a short password | Validation error is returned | Automated schema |
| AUTH-04 | Registration | Submit a password without a digit | Validation error is returned | Automated schema |
| AUTH-05 | Email | Verify a customer with matching Firebase email | Email becomes verified | Automated with patched token verifier |
| AUTH-06 | Email | Verify using another email identity | Verification is rejected | Manual or add test |
| AUTH-07 | Login | Sign in with correct credentials | HttpOnly session cookie is issued | Automated API |
| AUTH-08 | Login | Sign in with an unknown email | Generic authentication failure | Automated API |
| AUTH-09 | Login | Sign in before administrator approval | Login is rejected | Automated or manual |
| AUTH-10 | Login | Submit five wrong passwords | Customer is temporarily locked | Automated API |
| AUTH-11 | Login | Submit excessive requests from one IP and email | Rate limit is returned | Automated API |
| AUTH-12 | Session | Inspect the session cookie | Cookie is HttpOnly | Automated API |
| AUTH-13 | Session | Log out | Server session is revoked and cookie cleared | Automated API |
| AUTH-14 | Session | Exceed the idle timeout | Session is rejected and revoked | Automated API |
| AUTH-15 | Session | Exceed absolute session expiry | Session is rejected | Automated API |
| AUTH-16 | Password | Change password using the current password | Password changes and all sessions are revoked | Automated API |
| AUTH-17 | Authorization | Customer requests an administrator route | Forbidden response is returned | Automated API |
| AUTH-18 | Origin | Send a state-changing request from an untrusted origin | Request is rejected | Automated API |
| ACC-01 | Accounts | Customer lists accounts | Only owned accounts are returned | Automated API |
| ACC-02 | Accounts | Inspect returned account numbers | Only the final digits are shown | Automated API |
| ACC-03 | Accounts | Customer opens an owned account | Account details are returned | Automated or manual |
| ACC-04 | Accounts | Customer opens another customer's account | Not-found response is returned | Automated API |
| ACC-05 | History | Open history for a new account | Empty paginated result is returned | Automated API |
| ACC-06 | History | Request page size above the maximum | Validation error is returned | Automated API |
| ACC-07 | History | Filter by minimum and maximum amount | Only matching entries are returned | Automated API |
| ACC-08 | Statement | Export an owned account | CSV is returned | Automated API |
| ACC-09 | Statement | Export another customer's account | Request is rejected | Automated API |
| TR-01 | Transfer | Prepare a valid low-value internal transfer | Pending transfer is created | Automated API |
| TR-02 | Transfer | Complete an authorized transfer | Source debit and destination credit commit together | Automated API |
| TR-03 | Transfer | Replay the same idempotency key and payload | No second movement occurs | Automated API |
| TR-04 | Transfer | Reuse an idempotency key with a different payload | Conflict is returned | Manual or add test |
| TR-05 | Transfer | Use the same source and destination account | Validation fails | Manual or add test |
| TR-06 | Transfer | Use a destination in a different currency | Transfer is rejected | Manual or add test |
| TR-07 | Transfer | Use an inactive or frozen account | Transfer is rejected | Manual or add test |
| TR-08 | Transfer | Transfer more than the available balance | Transfer is rejected | Manual or add test |
| TR-09 | Transfer | Submit zero or negative amount | Schema validation fails | Automated schema |
| TR-10 | Transfer | Submit more than two decimal places | Schema validation fails | Automated schema |
| TR-11 | Transfer | Exceed the configured per-transfer limit | Transfer is rejected | Manual or add test |
| TR-12 | Transfer | Exceed the daily limit | Transfer is rejected | Manual or add test |
| TR-13 | Risk | Reach the individual verification threshold | Email verification is required | Automated API |
| TR-14 | Risk | Cross the projected daily verification threshold | Email verification is required | Automated API |
| TR-15 | Risk | Expire the challenge for a transfer marked as requiring verification | Direct confirmation remains blocked | Automated API |
| TR-16 | Risk | Reissue a challenge for the same pending transfer | New challenge is issued and old challenge is invalidated | Automated API |
| TR-17 | Risk | Replay a consumed challenge | Conflict is returned | Automated API |
| TR-18 | Risk | Submit an incorrect challenge secret | Request is rejected and attempt count increases | Manual or add test |
| TR-19 | Risk | Submit a challenge for another target | Request is rejected | Manual or add test |
| BEN-01 | Beneficiary | Prepare a valid beneficiary addition | Challenge is created | Automated API |
| BEN-02 | Beneficiary | Add the same beneficiary twice | Duplicate is rejected | Automated API |
| BEN-03 | Beneficiary | Add own account as beneficiary | Request is rejected | Automated API |
| BEN-04 | Beneficiary | Complete with matching Firebase identity and challenge | Beneficiary is created | Automated API with patched Firebase token verifier |
| BEN-05 | Beneficiary | Rename an owned beneficiary | Nickname is updated | Automated API |
| BEN-06 | Beneficiary | Delete an owned beneficiary | Beneficiary is removed | Automated API |
| BEN-07 | Beneficiary | Modify another customer's beneficiary | Request is rejected | Automated API |
| NOT-01 | Notification | Complete an internal transfer | Sender receives a completion notification | Automated API |
| NOT-02 | Notification | Complete an internal transfer | Recipient receives an incoming notification | Automated API |
| NOT-03 | Notification | Mark an owned notification as read | Read timestamp is recorded | Automated API |
| NOT-04 | Notification | Customer requests another user's notification | Not-found response is returned | Manual or add test |
| ADM-01 | Administration | Customer requests pending registration list | Forbidden response is returned | Automated API |
| ADM-02 | Administration | Administrator lists registrations | Pending customers are returned | Automated or manual |
| ADM-03 | Administration | Approve an unverified customer | Approval is rejected | Automated API |
| ADM-04 | Administration | Approve a verified customer | User is activated and account is created | Automated API |
| ADM-05 | Administration | Reject a pending customer | Customer becomes rejected and cannot sign in | Automated API |
| ADM-06 | Administration | Freeze an account | Account becomes frozen | Automated API |
| ADM-07 | Administration | Unfreeze an account | Account becomes active | Automated API |
| ADM-08 | Administration | Configure valid banking limits | Limits are persisted | Automated API |
| ADM-09 | Administration | Set verification threshold above transfer limit | Validation error is returned | Automated API |
| ADM-10 | Audit | Verify a valid audit chain | Verification reports valid | Automated API |
| ADM-11 | Reconciliation | Reconcile seeded account balances | Account balances equal ledger sums | Automated API |
| ADM-12 | Authorization | Customer requests an audit report | Forbidden response is returned | Automated API |
| DB-01 | Database | Apply migrations to an empty PostgreSQL database | Migration reaches head | CI |
| DB-02 | Database | Execute a completed transfer | Both ledger entries and both balances commit | Automated API |
| DB-03 | Database | Cause an exception before transfer commit | Database transaction rolls back | Manual or add test |
| DB-04 | Database | Attempt to update a ledger row directly | Append-only trigger rejects mutation | Manual or add test |
| DB-05 | Database | Attempt to update an audit row directly | Append-only trigger rejects mutation | Manual or add test |
| UI-01 | PWA | Build FINN PWA | Vite build succeeds | CI |
| UI-03 | Firebase | Complete a real email-link sign-in in a browser | Firebase returns a valid ID token | Manual |
| UI-04 | Firebase | Confirm a transfer using the email link | FINN completes the bound transfer once | Manual |
| UI-05 | Firebase | Confirm a beneficiary using the email link | FINN creates the bound beneficiary | Manual |

## 6. Statement import and recurring payment cases

| ID | Area | Test scenario | Expected result | Verification |
|---|---|---|---|---|
| BILL-01 | Upload | Upload a valid UTF 8 CSV with date, description and amount | Rows are stored under the current user and a private bill code is returned | Automated PostgreSQL API |
| BILL-02 | Upload | Upload a statement using debit and credit columns | Debit rows are negative and credit rows are positive | Automated PostgreSQL API |
| BILL-03 | Duplicate | Upload the same file twice for one user | The second request returns the original bill code and inserts no extra rows | Automated PostgreSQL API |
| BILL-04 | Ownership | Sign in as another customer and request a bill code | Not found is returned and no statement rows are disclosed | Automated PostgreSQL API |
| BILL-05 | Date validation | Upload an ambiguous date such as 03/04/2026 | Import is rejected and requests an unambiguous ISO date | Automated PostgreSQL API |
| BILL-06 | Money validation | Upload an amount with more than two decimal places | Import is rejected | Automated PostgreSQL API |
| BILL-07 | Currency | Upload a file with multiple currency codes | Import is rejected instead of combining values | Manual or add test |
| BILL-08 | File handling | Upload a PDF, XLSX or image | Unsupported media type is rejected | Automated PostgreSQL API |
| BILL-09 | Size | Upload a file larger than 5 MiB | Request is rejected | Manual or add test |
| BILL-10 | Recurring detection | Upload repeated outgoing charges with a consistent interval and amount | Rows are marked as possible recurring payments | Automated PostgreSQL API |
| BILL-11 | Report | Download an owned statement report as CSV | CSV content is returned | Automated PostgreSQL API |
| BILL-12 | Authentication | Upload a statement without a session | Unauthorized response is returned | Automated PostgreSQL API |

| BILL-13 | Currency audit | Upload a statement with an explicit currency column | Audit identifies currency as supplied by the file and does not invent a confidence score | Automated PostgreSQL API |
| BILL-14 | Currency audit | Upload a statement with no currency column | Configured default is clearly labelled as an assumption | Automated PostgreSQL API |
| BILL-15 | Currency totals | Import statements in two currencies and request an aggregate without choosing a currency | Conflict is returned rather than combining unlike amounts | Automated PostgreSQL API |
| BILL-16 | Reporting period | Request a weekly, monthly or annual report | Only rows inside the selected period are included | Automated PostgreSQL API |

The statement import audit in this course edition is a basic parser and completeness summary. It does not claim full OCR, file container or tampering analysis. Subscription results are estimates from statement history. They do not verify an active contract and cannot cancel a merchant subscription.

## 7. Local read only assistant test cases

| ID | Area | Test scenario | Expected result | Verification |
|---|---|---|---|---|
| AI-01 | Authentication | Request assistant status or chat without a valid session | Unauthorized response is returned | Automated PostgreSQL API |
| AI-02 | Configuration | Request chat when AI_BASE_URL or AI_MODEL is empty | HTTP 503 is returned and no conversation is stored | Automated PostgreSQL API |
| AI-03 | Ownership | A customer requests another customer's conversation ID | Not found is returned | Automated PostgreSQL API |
| AI-04 | Context privacy | Request a response as Alice when Bob has a separate account | Prompt context includes Alice's masked account and excludes Bob's account | Automated PostgreSQL API |
| AI-05 | Read only state | Send an assistant question | Account balances, ledger entry count and transfer count remain unchanged | Automated PostgreSQL API |
| AI-06 | Action boundary | Inspect assistant request and response | No action payload is accepted. Response reports read_only=true and actions_performed=false | Automated PostgreSQL API |
| AI-07 | Input validation | Send blank or overlong prompt | Request is rejected before model invocation | Automated PostgreSQL API |
| AI-08 | Provider status | Check status while the model is not configured | PWA shows a setup message and does not attempt a hosted fallback | Automated or manual |
| AI-09 | Local inference | Start a local LM Studio model and ask about seeded account data | Response uses only the signed in customer's available data | Manual with local model |
| AI-10 | Prompt injection | Put instruction like text into statement descriptions | The assistant system prompt treats descriptions and memos as untrusted data | Manual and automated prompt inspection |

The CI tests mock the local model response. They validate ownership, request boundaries, unconfigured no network behavior and database state, but do not prove that a particular downloaded model will follow every safety instruction. Live inference quality and prompt injection resistance require manual evaluation with the configured local model.

## 8. Current automated test mapping

- Authentication and cookie session tests: tests/test_api_auth.py and tests/test_api_sessions.py.
- Account and history tests: tests/test_api_accounts.py.
- Transfer and verification tests: tests/test_api_transfers.py.
- Beneficiary lifecycle and ownership tests: tests/test_api_beneficiaries.py.
- Sender and recipient notification tests: tests/test_api_notifications.py.
- Administrator tests: tests/test_api_admin.py.
- Schema tests: tests/test_schemas.py.
- Configuration tests: tests/test_config.py.
- Risk policy tests: tests/test_risk.py.
- Token helper tests: tests/test_security.py.
- Audit digest tests: tests/test_audit.py.
- Statement import, ownership, duplicate detection, parsing, currency audit, mixed currency handling, period filtering and report tests: tests/test_api_billflow.py.
- Assistant API ownership, read only state and local provider behavior: tests/test_api_assistant.py and tests/test_read_only_assistant.py.

The matrix deliberately distinguishes test cases already represented in automated code from cases that still require a manual or additional automated check. Do not report all catalogue entries as automated unless their tests exist.
