# FINN software requirements specification

## 1. Purpose and scope

FINN is an educational online banking prototype for the Introduction to Software Engineering project. It demonstrates customer onboarding, account viewing, internal transfers, beneficiary management, administrator controls, audit records and reconciliation using synthetic data.

FINN does not connect to a bank, payment network, card scheme, clearing service or real customer account. No real money or personal financial data may be used. This boundary is a requirement, not merely a disclaimer.

## 2. Stakeholders and actors

| Stakeholder or actor | Interest and responsibility |
|---|---|
| Customer | Registers, verifies email, reviews accounts, transfers between FINN accounts and manages saved recipients. |
| Administrator | Reviews registrations, freezes or unfreezes accounts, changes configured limits and reviews audit and reconciliation results. |
| Firebase Authentication | Confirms control of the email address and issues signed identity tokens. |
| PostgreSQL | Persists customer, account, transfer, ledger, session, challenge and audit data. |
| Student developer | Implements, tests, documents and explains the system. |
| Instructor | Assesses the requirements, models, project records, implementation and demonstration. |

## 3. Functional requirements

| ID | Requirement | Priority | Acceptance condition |
|---|---|---|---|
| FR-01 | Customer registration | Must | A customer can submit a valid name, email, optional phone and password. The account is created in pending status. |
| FR-02 | Email ownership verification | Must | Firebase email-link sign-in returns an ID token that the backend verifies. The matching FINN customer becomes email verified. |
| FR-03 | Administrator approval | Must | An administrator may approve only a pending customer whose email is verified. Approval creates an active account. |
| FR-04 | Registration rejection | Should | An administrator can reject a pending registration. The rejected customer cannot sign in. |
| FR-05 | Customer login | Must | A verified, approved customer can sign in with the registered email and password. |
| FR-06 | Login abuse controls | Must | Repeated failed logins trigger a temporary account lock. Repeated requests from one IP and email identity are throttled. |
| FR-07 | Session lifecycle | Must | The backend issues an opaque session in an HttpOnly cookie and supports idle expiry, absolute expiry, logout and revocation. |
| FR-08 | Account overview | Must | A customer can view only their own accounts, with account numbers masked. |
| FR-09 | Transaction history | Must | A customer can view paginated history for an account they own. |
| FR-10 | History filters | Should | A customer can filter history by date, amount and reference or description. |
| FR-11 | Statement export | Should | A customer can download a CSV statement for an account they own. |
| FR-12 | Transfer preparation | Must | A customer can prepare an internal transfer between different active FINN accounts in the same currency. |
| FR-13 | Transfer validation | Must | The backend checks account ownership, account state, currency, amount, available balance and configured limits. |
| FR-14 | Risk verification | Must | A transfer that meets the configured individual or projected daily risk threshold requires fresh Firebase email-link proof. |
| FR-15 | Atomic transfer execution | Must | The backend debits and credits both accounts in one PostgreSQL transaction and writes matching ledger entries. |
| FR-16 | Transfer idempotency | Must | Repeating a request with the same idempotency key and same payload does not move money twice. Reusing the key for a different payload is rejected. |
| FR-17 | Challenge lifecycle | Must | A sensitive-operation challenge is bound to a customer, purpose and target. It expires, has a retry limit and can be consumed only once. Reissuing a link invalidates the previous challenge. |
| FR-18 | Beneficiary management | Should | A customer can add a verified beneficiary, rename it and remove it. |
| FR-19 | Customer profile | Should | A customer can update their display name and phone number. |
| FR-20 | Password change | Should | A customer can change their password after validating the current password. Existing sessions are revoked. |
| FR-21 | Notifications | Should | Completed transfers create database notifications for the sender and recipient. A customer can view and mark notifications as read. |
| FR-22 | Account controls | Must | An administrator can freeze or unfreeze an account. Frozen accounts cannot send or receive transfers. |
| FR-23 | Banking limits | Must | An administrator can read and update per-transfer, daily and email-verification limits. |
| FR-24 | Audit history | Must | Sensitive events create append-only, hash-chained audit entries. An administrator can inspect and verify the chain. |
| FR-25 | Reconciliation | Must | An administrator can compare each account balance with the sum of its ledger entries. |
| FR-26 | Service health | Should | The API health endpoint confirms the PostgreSQL connection. |
| FR-27 | Statement import | Should | An authenticated customer can upload a UTF 8 CSV or TXT statement up to 5 MiB. The parser validates dates, descriptions, amounts and currency before storing normalized rows in PostgreSQL. |
| FR-28 | Statement ownership | Must | A customer can list, inspect and export only statement imports and transaction rows associated with their own user ID. |
| FR-29 | Duplicate statement protection | Should | Uploading the exact same file again for the same customer returns the existing statement reference without inserting rows again. |
| FR-30 | Statement analysis | Should | A customer can view income, spending, net cash flow, category totals and a CSV report for an owned statement. |
| FR-31 | Recurring payment detection | Could | FINN can identify possible recurring outgoing payments from repeated merchant descriptions, payment intervals and amount consistency. Results are labelled as estimates, not verified subscriptions. |
| FR-32 | Currency safe aggregation | Must | Aggregate statement summaries never add amounts from different currencies. A customer with more than one imported currency must select a currency before requesting a total. |
| FR-33 | Read only personal finance assistant | Could | An authenticated customer can ask questions about their own masked account balances, recent posted ledger entries and uploaded statement rows. Responses must identify missing data rather than invent it. |
| FR-34 | Assistant conversation privacy | Must | Assistant conversations are stored in PostgreSQL and can only be read by their owner. The local model receives only the authenticated customer's bounded finance context. |
| FR-35 | Local model boundary | Must | The assistant uses an explicitly configured local model endpoint. It has no transfer, approval, beneficiary or subscription cancellation tools and cannot change account state. |

## 4. Non-functional requirements

| ID | Quality attribute | Requirement and measurable check |
|---|---|---|
| NFR-01 | Security | Every customer data route requires an active authenticated session. Administrative routes require the administrator role. |
| NFR-02 | Data integrity | Monetary values use PostgreSQL NUMERIC(18,2) and Python Decimal. A transfer is all-or-nothing. |
| NFR-03 | Concurrency | Source and destination rows are locked in a stable order before balances change. |
| NFR-04 | Auditability | Transfer, account-control, customer and authentication events are recorded. Ledger and audit records reject ordinary update or delete operations. |
| NFR-05 | Privacy | Account numbers are masked in customer and administrator list responses. Synthetic data is used for development and demonstration. |
| NFR-06 | Maintainability | API, schemas, dependencies, repositories, services and event observers are separated into explicit modules. |
| NFR-07 | Portability | A developer can start PostgreSQL 16 with Docker Compose and run the API and the React PWA using documented commands. |
| NFR-08 | Reliability | PostgreSQL transactions, unique constraints, idempotency and migrations protect core state changes. |
| NFR-09 | Usability | Forms provide field validation and readable success or error messages. Customer and administrator flows are separated. |
| NFR-10 | Testability | Backend rules are covered by automated unit and PostgreSQL integration tests. The FINN PWA has a build check in CI. |
| NFR-11 | Configuration safety | Production configuration rejects development secrets, debug mode, insecure origins and a missing Firebase project ID. |
| NFR-12 | Deployment boundary | The course prototype must not be described as a regulated bank or used to handle real funds. |
| NFR-13 | Upload safety | Statement uploads are restricted to UTF 8 CSV or TXT, a 5 MiB file limit and 20,000 rows. Ambiguous dates, mixed currencies and amounts with more than two fractional digits are rejected. Raw uploaded file bytes are parsed in memory and are not written to disk. |
| NFR-14 | Statement privacy | Imported statement rows and references are scoped by the authenticated user ID. The import digest is unique per user to prevent exact duplicate imports. |
| NFR-15 | Local AI privacy | The AI model endpoint is blank by default and accepts only local hostnames. The assistant sends only bounded, customer scoped context to the configured local model. |

## 5. Business rules

1. A new customer starts in pending status and cannot sign in before verification and administrator approval.
2. Email-link verification is not a six-digit numeric email OTP.
3. Internal transfers require two different active accounts with the same currency.
4. A customer may debit only an account that they own.
5. A transfer amount must be positive and have no more than two fractional digits.
6. A transfer must remain within both per-transaction and daily limits.
7. A transfer requiring email proof remains marked as requiring verification even when its challenge expires.
8. An idempotency key is unique and tied to its first request payload.
9. Completed transfers produce one debit ledger entry and one credit ledger entry.
10. Ledger and audit rows are append-only. Corrections require compensating entries and a new audit event.
11. An administrator cannot approve an unverified customer.
12. Frozen or closed accounts cannot participate in a transfer.

## 6. Scope exclusions

External payments, cash withdrawal, deposits through a real provider, card issuance, interest calculation, loan processing, KYC/AML, sanctions screening, fraud operations, interbank settlement, regulatory reporting, PDF and image statement OCR, and cancellation of third party subscriptions are outside the current prototype. Statement analysis is limited to basic CSV and TXT parsing and heuristic categorization. These exclusions prevent the user interface from implying that the system is a real bank.

## 7. Requirements traceability

| Requirement group | Main implementation | Primary tests |
|---|---|---|
| FR-01 to FR-07 | app/routers/auth.py, app/dependencies.py, app/security.py | tests/test_api_auth.py, tests/test_api_sessions.py |
| FR-08 to FR-11 | app/routers/banking.py | tests/test_api_accounts.py |
| FR-27 to FR-32 | app/routers/billflow.py, app/models.py and migration 0004 | tests/test_api_billflow.py |
| FR-33 to FR-35 | app/routers/assistant.py, app/services/read_only_assistant.py, assistant models and migration 0005 | tests/test_api_assistant.py |
| FR-12 to FR-17 | app/routers/banking.py, app/routers/verification.py, app/services/transfers.py | tests/test_api_transfers.py |
| FR-18 | app/routers/banking.py and verification service | tests/test_api_beneficiaries.py |
| FR-21 | app/routers/banking.py and notification service | tests/test_api_notifications.py |
| FR-22 to FR-25 | app/routers/admin.py, audit and limits services | tests/test_api_admin.py and tests/test_audit.py |
| NFR-02 and NFR-03 | app/models.py, PostgreSQL migrations and transfer service | PostgreSQL integration tests |
| NFR-11 | app/config.py and app/database.py | tests/test_config.py |

Update this table whenever routes, modules or test names change.