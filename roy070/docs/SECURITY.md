# FINN security controls and known limitations

## Implemented application controls

- Bcrypt password hashes, minimum password length and a UTF-8 byte limit compatible with bcrypt.
- Login throttling per IP and email identity, failed-login counter and temporary account lockout.
- Random opaque sessions stored as hashes, HttpOnly cookie delivery, idle timeout, absolute expiry, logout and password-change revocation.
- Firebase Admin SDK ID-token verification, email-verified claim check, expected Firebase project and recent authentication time.
- Operation challenge bound to customer, purpose and target record, hashed challenge secret, expiry, failed-attempt limit and one-time consumption.
- Customer ownership checks on account and transfer reads and mutations.
- Administrator role check on management routes.
- Decimal money, PostgreSQL NUMERIC columns, balance constraints, row locks, same-currency restriction, transaction limits and daily limits.
- Unique idempotency key, unique account number, unique customer email and beneficiary uniqueness constraint.
- Append-only ledger and audit-log database triggers, hash-chained audit events and account-to-ledger reconciliation.
- Exact CORS allowlist and baseline security response headers.
- Customer scoped statement imports, 5 MiB upload limit, 20,000 row limit, strict UTF 8 parsing, date and decimal validation, duplicate file hash protection, and statement queries filtered by the authenticated user.
- Optional local FINN AI with a local hostname allowlist, bounded customer context, masked account numbers, customer owned conversation history, bounded prompts and no model tool calls.
- Assistant status and chat routes require an authenticated customer session. Conversation reads are filtered by conversation ID and user ID.
- Production configuration rejects example or development secrets, debug mode, missing Firebase project ID, non-HTTPS frontend origins, wildcard or local CORS origins, and uses PostgreSQL TLS.

## Known gaps and deployment blockers

This project is a course prototype. It is not ready to handle real customer funds or real personal financial information. The following work is still required for any real-world use:

- Independent architecture and application security review, threat modelling and penetration testing.
- Real identity verification, KYC/AML screening, sanctions screening, suspicious activity handling and regulatory licensing.
- Integration with a regulated banking/payment partner and settlement/reconciliation arrangements.
- Managed secrets, key rotation, workload identity and strict database role separation.
- CSRF token design for the chosen production hosting topology, rate limiting at an API gateway, bot protection and abuse monitoring.
- Tested backup/restore, point-in-time recovery, disaster recovery, monitoring, alerting and incident response.
- Centralized tamper-resistant audit export, retention policy and privileged-admin separation.
- Transaction approval policy and fraud review beyond the simple threshold policy used here.
- Security requirements for browser caching, CSP, dependency scans, software bill of materials and deployment provenance.
- Privacy policy, retention/deletion controls, consent, legal review and accessibility review.
- A formal privacy and retention design for customer uploaded statements. The current course implementation stores normalized transaction values in PostgreSQL and does not retain the raw uploaded file, but it has not undergone a privacy impact assessment or independent security review.
- The local model can still produce incorrect or unsafe natural language despite the read only API design. System prompts are not a security boundary by themselves. The API exposes no action tools, and independent model safety evaluation has not been performed.
- Assistant conversation text is stored in PostgreSQL as ordinary application data. Database access, backups and retention policies must protect it like other customer information.

## Secrets and workload identity

The backend uses Google Application Default Credentials through Firebase Admin SDK. Local developers should authenticate with `gcloud auth application-default login`. On Google Cloud, attach a dedicated least-privileged service account to the runtime. For supported external workloads, use Workload Identity Federation. Avoid user-managed service-account private keys. Do not store credentials in PostgreSQL, frontend bundles, source control, container images, or application logs. `GOOGLE_APPLICATION_CREDENTIALS` should be used only for an ADC credential configuration when required, such as an external-account federation configuration, not as a routine service-account-key path.

Never commit `.env`, Firebase service-account private keys, database passwords, real account data, real customer information, real customer statements or assistant conversation exports. The statement importer is for synthetic demonstration files only. The CI secret is a disposable test value only.
