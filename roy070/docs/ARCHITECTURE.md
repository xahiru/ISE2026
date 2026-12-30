# FINN system architecture

## System boundary

FINN is a course-scale online banking prototype for synthetic data. It supports account registration, email verification, administrator approval, customer account views, internal transfers, beneficiaries, customer uploaded statement analysis and administrative oversight. It does not connect to external payment rails, card networks, clearing systems, real identity providers, or real customer funds.

## Container and component view

```mermaid
flowchart TB
    Customer[Customer browser]
    Admin[Administrator browser]
    PWA[FINN progressive web app]
    API[FastAPI REST API]
    Auth[Authentication and session service]
    Domain[Account, beneficiary and transfer services]
    Risk[Risk policy and verification challenge]
    Audit[Audit and notification observers]
    Assistant[Read only assistant service]
    LocalModel[Local LM Studio model server]
    Firebase[Firebase Authentication]
    DB[(PostgreSQL)]
    Customer --> PWA
    Admin --> PWA
    PWA -->|HTTPS, HttpOnly session cookie| API
    API --> Auth
    API --> Domain
    Domain --> Risk
    Risk --> Firebase
    Auth --> Firebase
    Auth --> DB
    Domain --> DB
    Audit --> DB
    API --> Assistant
    Assistant -->|Customer scoped context| LocalModel
    Assistant --> DB
```

The `web-app/` PWA is the single client of the FastAPI and PostgreSQL banking API. It uses the server-managed HttpOnly session cookie for both customer and administrator workflows: registration and sign-in, email verification, password reset, operation verification, KYC, dashboard, account activity, internal transfers, beneficiaries, notifications, Bills, Subscriptions, administration and the read-only assistant. The statement analysis router stores normalized statement rows in PostgreSQL and scopes every read to the current user. The PWA AI chat calls a separate read only assistant. Its API builds a bounded data snapshot from the authenticated customer's masked accounts, recent posted ledger entries and recent uploaded statement rows. It sends that context to a configured local LM Studio compatible model server. No hosted provider is enabled by default. The assistant has no database credentials or action tools, and cannot prepare or approve transfers, add beneficiaries or cancel subscriptions. Conversations are stored in PostgreSQL and scoped by user ID.

## Backend layers

- Routers define HTTP endpoints, parse requests and map domain errors to HTTP status codes.
- Pydantic schemas validate input and define response shapes.
- Dependencies enforce customer and administrator authentication.
- Repositories isolate account and transfer retrieval patterns.
- Services enforce transfer rules, risk policy, limits and Firebase token verification.
- Event observers create audit records and customer notifications after a completed transfer.
- SQLAlchemy models map the domain to PostgreSQL.
- Alembic manages schema changes.

## Transfer sequence

```mermaid
sequenceDiagram
    actor C as Customer
    participant UI as React
    participant API as FastAPI
    participant DB as PostgreSQL
    participant FB as Firebase Auth
    C->>UI: Enter source, recipient and amount
    UI->>API: POST /transfers/prepare
    API->>DB: Validate owner, status, currency, limits and idempotency
    API->>DB: Persist pending transfer and challenge when needed
    API-->>UI: Transfer reference and verification requirement
    alt Email proof required
        UI->>FB: Send Firebase email sign-in link
        FB-->>C: Email link
        C->>FB: Complete email-link sign-in
        FB-->>UI: Firebase ID token
        UI->>API: POST /verification/complete
        API->>FB: Verify ID token and email claims
        API->>DB: Lock challenge, accounts and transfer
    else No additional email proof required
        UI->>API: POST /transfers/{id}/confirm
        API->>DB: Lock accounts and transfer
    end
    API->>DB: Debit, credit, append ledger, audit and notification
    API-->>UI: Completed receipt
    UI-->>C: Show receipt
```

## Persistence model

```mermaid
erDiagram
    USERS ||--o{ ACCOUNTS : owns
    USERS ||--o{ API_SESSIONS : has
    USERS ||--o{ BENEFICIARIES : saves
    ACCOUNTS ||--o{ BENEFICIARIES : destination
    USERS ||--o{ TRANSFERS : creates
    ACCOUNTS ||--o{ TRANSFERS : source
    ACCOUNTS ||--o{ TRANSFERS : destination
    TRANSFERS ||--o{ LEDGER_ENTRIES : posts
    ACCOUNTS ||--o{ LEDGER_ENTRIES : records
    USERS ||--o{ OPERATION_CHALLENGES : requests
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o{ STATEMENT_IMPORTS : uploads
    STATEMENT_IMPORTS ||--o{ STATEMENT_TRANSACTIONS : contains
    USERS ||--o{ STATEMENT_TRANSACTIONS : owns
    USERS ||--o{ ASSISTANT_CONVERSATIONS : owns
    ASSISTANT_CONVERSATIONS ||--o{ ASSISTANT_MESSAGES : contains
    USERS ||--o{ ASSISTANT_MESSAGES : author
    USERS ||--o{ AUDIT_LOG : actor
```

## Data and transaction rules

- Monetary values use PostgreSQL `NUMERIC(18,2)` and Python `Decimal`. JavaScript floating point is display-only.
- A transfer debits one account and credits another within a single PostgreSQL transaction.
- Account rows are locked in stable order with `SELECT ... FOR UPDATE` before balances change.
- Idempotency keys are unique. Reusing a key with a different payload is rejected.
- A transfer cannot debit an account unless the user owns it and both accounts are active and use the same currency.
- Ledger entries are append-only by database trigger. The administrator can run a balance-to-ledger reconciliation.
- Audit events are hash chained and protected from ordinary update and delete statements by a database trigger.

## Statement import and analysis

The BillFlow router accepts UTF 8 CSV and TXT files up to 5 MiB. It parses the upload in memory and stores normalized rows in PostgreSQL. The `statement_imports` table stores owner, short bill code, source filename, SHA 256 digest, currency, row count, date range and a basic audit summary. The `statement_transactions` table stores each normalized row using PostgreSQL `NUMERIC(18,2)` for the amount. A user and file digest uniqueness constraint prevents importing the exact same file twice for one customer. A user and bill code uniqueness constraint prevents reference collisions within a customer account.

The parser requires a transaction date, description and amount, or separate debit and credit columns. Ambiguous numeric dates, mixed currencies and more than two decimal places are rejected. Every bill lookup includes the authenticated user ID. The recurring payment detector groups outgoing rows by normalized merchant and currency, then checks the observed date interval and amount variation. Its output is an estimate from uploaded statement history, not evidence of a current merchant contract. The current course edition does not initiate subscription cancellations.

The current audit response records basic parser and completeness checks and deliberately uses a review verdict when the currency is inferred. It is not a replacement for the earlier full document container, OCR and tampering analysis pipeline. PDF, XLSX, image and OCR ingestion are not enabled here.

## Read only local assistant data flow

The assistant router exposes status, chat and conversation read endpoints. All endpoints require an active customer session. The service queries account rows using the current user's owner ID, posted ledger entries through the user's accounts, and uploaded statement rows using the current user's ID. Account numbers are reduced to their last four digits before the data is passed to the model. The raw user question and a maximum of 12 earlier conversation messages are combined with this snapshot. The service calls the configured local OpenAI compatible `/v1/chat/completions` endpoint with no tools or function definitions.

The local model URL is blank by default and configuration rejects non local hostnames. A model status check reads `/v1/models` and verifies that the configured model identifier is present. If no local server or matching model is available, chat returns HTTP 503 and the PWA displays a configuration message. Conversation history is stored as user and assistant text in PostgreSQL. Every query is scoped to both conversation ID and authenticated user ID. The assistant route does not call transfer, beneficiary or subscription action services.

## Authentication and session model

Passwords are hashed with bcrypt. FINN stores a hash of a random opaque session token, not the raw token. The browser receives the token in an `HttpOnly` cookie. Session idle timeout, absolute expiry and revocation are checked by the API. Firebase email-link authentication proves that the user controls the registered email address. Firebase ID tokens are verified by the Firebase Admin SDK on the backend.

The email-link flow is not a six-digit email OTP. An additional FINN challenge binds a successful Firebase identity proof to a user, operation purpose, target record, expiry and one-time consumption state.

## Assistant persistence and provider boundary

`assistant_conversations` stores a conversation owner, title and next message sequence. `assistant_messages` stores only user and assistant text with a unique sequence per conversation. Both tables have user ownership foreign keys. The router checks that the conversation belongs to the current user on every read and append. The service sends a maximum of 12 previous messages, up to 40 recent ledger entries and up to 40 uploaded statement rows, along with masked account details. The conversation read endpoint returns a maximum of 50 recent messages.

The local model service uses the OpenAI compatible `/v1/models` and `/v1/chat/completions` endpoints. Configuration is empty by default and rejects non local hostnames. The model receives no tools, credentials, database connections or action payloads. This is an application level read only design. Natural language output is not guaranteed to be correct, and the system prompt alone is not a security boundary. The backend enforces the no action property by not exposing banking action tools to this route.

## Deployment boundary

Firebase Admin uses Google Application Default Credentials. Local development uses `gcloud auth application-default login`; Google Cloud workloads should use a dedicated attached service account; supported external workloads should use Workload Identity Federation. Do not store service-account private keys in PostgreSQL. For a real deployment, put the PWA and the API behind a same-site HTTPS topology, configure exact CORS origins, use managed PostgreSQL with backups and point-in-time recovery, use a managed identity for Firebase Admin access, and send logs to a protected central service. Independent security review, penetration testing, legal review and regulatory approval are outside this course repository.
