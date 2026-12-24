# Architecture decision records

## ADR-001: PostgreSQL is the only application database

**Status:** Accepted

**Decision:** Use PostgreSQL for all application persistence. Do not introduce SQLite as a fallback.

**Reason:** The transfer system requires row-level locking, constraints, reliable concurrent transactions, JSON audit metadata and migration discipline. SQLite's locking model is not a suitable substitute for these banking exercises. Configuration rejects non-PostgreSQL database URLs.

**Consequences:** Local development requires PostgreSQL 16 through Docker Compose or a local server. Alembic owns schema changes.

## ADR-002: Firebase email-link verification on Spark

**Status:** Accepted for the course prototype

**Decision:** Use Firebase Authentication passwordless email-link sign-in. Verify the returned Firebase ID token on the backend.

**Reason:** Firebase does not provide a native six-digit numeric email OTP flow through its standard client SDK. Email-link sign-in is supported by Firebase Authentication and can be used on the Spark plan within its quotas.

**Consequences:** The feature must be called email-link verification, not numeric email OTP. The backend adds a purpose-bound FINN challenge for sensitive actions. The free plan's email quota is small, so this is intended for low-volume course demonstrations, not a production banking customer base.

## ADR-003: Internal transfers only

**Status:** Accepted

**Decision:** Only allow transfers between active FINN accounts using the same currency.

**Reason:** External money movement requires a regulated payment or banking partner, settlement, reconciliation and compliance work not included in this assignment.

**Consequences:** The UI must not imply that users can send money to real bank accounts.

## ADR-004: Decimal money and immutable ledger

**Status:** Accepted

**Decision:** Use `NUMERIC(18,2)` in PostgreSQL, `Decimal` in Python, and append-only ledger entries.

**Reason:** Binary floating-point arithmetic must not determine balances. A ledger makes reconciliation and transfer history explicit.

**Consequences:** Any balance adjustment requires a new ledger entry and an audit event. Direct historical edit or delete is not supported.

## ADR-005: Opaque server-side sessions

**Status:** Accepted

**Decision:** Generate random opaque session secrets, store only their SHA-256 hashes, and deliver the secret via an `HttpOnly` cookie.

**Reason:** Browser scripts should not read the session secret. Server-side session rows support idle timeout, absolute expiry and revocation.

**Consequences:** Frontend fetch calls must use credentials. Production front end and API should share a site boundary and use HTTPS.
