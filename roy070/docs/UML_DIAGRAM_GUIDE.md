# FINN UML and system modelling guide

The diagrams below describe the course implementation. Keep them aligned with the actual routes and model classes when code changes.

## 1. Use-case diagram

~~~mermaid
flowchart LR
    Customer([Customer])
    Admin([Administrator])
    Firebase([Firebase Authentication])
    Customer --> Register((Register))
    Customer --> Verify((Verify email))
    Customer --> Login((Sign in))
    Customer --> Accounts((View accounts))
    Customer --> History((View transaction history))
    Customer --> Transfer((Transfer internally))
    Customer --> Beneficiaries((Manage beneficiaries))
    Customer --> Profile((Update profile))
    Customer --> Statement((Export statement))
    Admin --> Approve((Approve or reject registration))
    Admin --> Freeze((Freeze or unfreeze account))
    Admin --> Limits((Configure limits))
    Admin --> Audit((Review audit trail))
    Admin --> Recon((Reconcile balances))
    Firebase --> Verify
    Firebase --> Transfer
    Firebase --> Beneficiaries
~~~

## 2. Component and deployment view

~~~mermaid
flowchart TB
    Browser[Customer or administrator browser]
    PWA[FINN PWA]
    API[FastAPI REST API]
    Router[API routers]
    Auth[Authentication and authorization]
    Services[Banking, risk, limits, audit and notifications]
    Repositories[Account and transfer repositories]
    ORM[SQLAlchemy ORM]
    DB[(PostgreSQL)]
    Firebase[Firebase Authentication]
    Browser --> PWA
    PWA -->|HTTPS and HttpOnly session cookie| API
    API --> Router
    Router --> Auth
    Router --> Services
    Services --> Repositories
    Auth --> Firebase
    Auth --> ORM
    Repositories --> ORM
    ORM --> DB
    Services --> DB
~~~

## 3. Transfer sequence diagram

~~~mermaid
sequenceDiagram
    actor Customer
    participant UI as React
    participant API as FastAPI
    participant Risk as Risk policy
    participant Firebase
    participant DB as PostgreSQL
    Customer->>UI: Enter transfer details
    UI->>API: POST /api/transfers/prepare
    API->>DB: Check key, owner, account state and balance
    API->>Risk: Evaluate amount and projected daily total
    Risk-->>API: Verification required or not required
    API->>DB: Store pending transfer and challenge
    API-->>UI: Transfer reference and challenge result
    alt Email verification required
        UI->>Firebase: Request email sign-in link
        Firebase-->>Customer: Email sign-in link
        Customer->>Firebase: Complete email link
        Firebase-->>UI: Signed Firebase ID token
        UI->>API: POST /api/verification/complete
        API->>Firebase: Verify ID token and recent auth time
        API->>DB: Lock user, challenge, transfer and accounts
    else Verification not required
        UI->>API: POST /api/transfers/{id}/confirm
        API->>DB: Lock transfer and accounts
    end
    API->>DB: Debit source, credit destination
    API->>DB: Append ledger, audit and notification records
    API-->>UI: Completed receipt
    UI-->>Customer: Show reference and amount
~~~

## 4. Registration activity diagram

~~~mermaid
flowchart TD
    Start((Start)) --> Enter[Customer enters registration details]
    Enter --> Validate{Input valid?}
    Validate -- No --> Errors[Display field errors]
    Errors --> Enter
    Validate -- Yes --> Create[Create pending user]
    Create --> Send[Request Firebase email link]
    Send --> Click[Customer opens email link]
    Click --> Firebase{Firebase sign in valid?}
    Firebase -- No --> Resend[Request another link]
    Resend --> Send
    Firebase -- Yes --> Token[PWA obtains Firebase ID token]
    Token --> Backend[Backend verifies token and matching email]
    Backend --> Verified{Identity accepted?}
    Verified -- No --> Reject[Display verification error]
    Verified -- Yes --> Pending[Mark customer email verified]
    Pending --> Admin[Administrator reviews registration]
    Admin --> Decision{Approve?}
    Decision -- No --> Rejected[Mark registration rejected]
    Decision -- Yes --> Account[Create active account]
    Account --> End((Complete))
    Rejected --> End
~~~

## 5. Transfer state model

~~~mermaid
stateDiagram-v2
    [*] --> Pending: prepare
    Pending --> Pending: issue or reissue challenge
    Pending --> Completed: validation and atomic commit
    Pending --> Pending: invalid or expired challenge
    Completed --> Completed: replay with same idempotency key
    Completed --> [*]
~~~

The transfer record stores requires_verification. An expired challenge does not clear that flag. A replacement challenge is issued through a retry of the same idempotent preparation request. A completed transfer is not executed again.

## 6. Domain class diagram

~~~mermaid
classDiagram
    class User {
      +id
      +email
      +full_name
      +password_hash
      +firebase_uid
      +email_verified
      +role
      +status
      +failed_login_attempts
      +locked_until
    }
    class Account {
      +id
      +owner_id
      +account_number
      +account_type
      +currency
      +balance
      +status
      +daily_limit
    }
    class Beneficiary {
      +id
      +owner_id
      +destination_account_id
      +nickname
    }
    class Transfer {
      +id
      +reference
      +created_by
      +source_account_id
      +destination_account_id
      +amount
      +currency
      +idempotency_key
      +status
      +requires_verification
    }
    class LedgerEntry {
      +id
      +transfer_id
      +account_id
      +amount
      +balance_after
      +entry_type
    }
    class ApiSession {
      +id
      +user_id
      +token_hash
      +expires_at
      +revoked_at
    }
    class OperationChallenge {
      +id
      +user_id
      +purpose
      +target_id
      +challenge_hash
      +expires_at
      +consumed_at
      +attempts
      +created_at
    }
    class AuditLog {
      +id
      +actor_id
      +event_type
      +entity_type
      +previous_hash
      +entry_hash
    }
    class Notification {
      +id
      +user_id
      +title
      +message
      +read_at
    }
    User "1" --> "0..*" Account : owns
    User "1" --> "0..*" ApiSession : signs in
    User "1" --> "0..*" Beneficiary : saves
    User "1" --> "0..*" Transfer : creates
    User "1" --> "0..*" OperationChallenge : requests
    User "1" --> "0..*" Notification : receives
    Account "1" --> "0..*" Transfer : source
    Account "1" --> "0..*" Transfer : destination
    Account "1" --> "0..*" LedgerEntry : has entries
    Transfer "1" --> "2" LedgerEntry : posts
~~~

## 7. Model and API consistency rules

- User status values are pending, active, rejected and suspended.
- Account status values are active, frozen and closed.
- Transfer state values are pending, completed and reversed. The current route set completes transfers; a reversal workflow is not implemented.
- Monetary fields use Decimal in Python and NUMERIC(18,2) in PostgreSQL.
- Firebase verifies email ownership. FINN challenges bind that proof to a transfer or beneficiary operation.
- The PWA is the single integrated client. Keep its routes and screens aligned with the API and the use-case catalogue.
