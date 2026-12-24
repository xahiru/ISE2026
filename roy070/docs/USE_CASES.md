# FINN use cases and user stories

## 1. Actors

- **Customer:** a registered person using the FINN PWA.
- **Administrator:** a privileged operator managing onboarding and account controls.
- **Firebase Authentication:** the external identity service used for email-link verification.
- **PostgreSQL:** the persistence system used by the API.

## 2. Use-case catalogue

| Use case | Primary actor | Outcome |
|---|---|---|
| UC-01 Register | Customer | Pending FINN customer record is created. |
| UC-02 Verify email | Customer and Firebase | Backend records verified email ownership. |
| UC-03 Approve customer | Administrator | Customer becomes active and receives a zero-balance account. |
| UC-04 Sign in and sign out | Customer or administrator | Opaque server-side session is created or revoked. |
| UC-05 View accounts | Customer | Own account summary is displayed with masked account numbers. |
| UC-06 View transaction history | Customer | A paginated, filtered transaction list is shown. |
| UC-07 Export statement | Customer | A CSV statement for an owned account is downloaded. |
| UC-08 Prepare transfer | Customer | A pending internal transfer is validated and stored. |
| UC-09 Verify and complete transfer | Customer and Firebase | The transfer is authorized and completed exactly once. |
| UC-10 Manage beneficiaries | Customer and Firebase | A verified beneficiary is added, renamed or removed. |
| UC-11 Update profile | Customer | Name and phone details are changed. |
| UC-12 Change password | Customer | Password is updated and existing sessions are revoked. |
| UC-13 Review customers | Administrator | Pending and active customers are listed. |
| UC-14 Control account | Administrator | An account is frozen or unfrozen. |
| UC-15 Configure limits | Administrator | Banking policy values are changed and audited. |
| UC-16 Review audit and reconciliation | Administrator | Audit integrity and account-to-ledger equality are checked. |
| UC-17 Ask FINN AI | Customer | A read only local assistant explains the customer's masked balances, recent ledger entries and uploaded statement rows. |

## 3. Detailed use case UC-01 and UC-02: customer registration and email verification

**Preconditions:** The customer can access the FINN web application. Firebase Authentication is configured and email-link sign-in is enabled.

**Main flow:**

1. The customer opens the registration page.
2. The customer enters a name, email, optional phone and password.
3. React validates required fields and sends the request to POST /api/auth/register.
4. The API validates the payload, checks email uniqueness, hashes the password and creates a pending user.
5. The PWA requests a Firebase email sign-in link for the registered email.
6. The customer opens the link and completes the Firebase passwordless sign-in.
7. Firebase returns an ID token to the web application.
8. React sends the ID token to POST /api/auth/verify-email.
9. The API verifies the token through the Firebase Admin SDK, checks the email and Firebase UID, marks the customer email verified and appends an audit event.
10. The customer sees confirmation that administrator approval is still required.

**Alternative flows and exceptions:**

- If the email already exists, the API returns a conflict and does not create another customer.
- If the Firebase link is expired or invalid, the customer requests a new link.
- If Firebase configuration is missing, the interface displays the configuration error and the record remains pending.
- If the Firebase token email does not match the submitted FINN email, verification is rejected.
- If the Firebase UID is already linked to a different account, verification is rejected.

**Postconditions:** A pending user record exists and email ownership is recorded. No bank account is created until administrator approval.

## 4. Detailed use case UC-08 and UC-09: internal transfer

**Preconditions:** The customer is active, email verified and authenticated. The customer owns an active source account. The destination account exists and is active.

**Main flow:**

1. The customer selects a source account and enters the destination account number, amount and description.
2. React creates an idempotency key and sends POST /api/transfers/prepare.
3. The API checks key reuse, account ownership, account state, same-currency rules, amount precision, available funds and configured limits.
4. The risk policy checks the individual amount and projected daily total.
5. The API persists a pending transfer and, when required, a purpose-bound email challenge.
6. If email proof is required, React requests a Firebase email link. The customer opens it and completes sign-in.
7. React submits the Firebase ID token and FINN challenge to POST /api/verification/complete.
8. The backend checks the Firebase identity, challenge owner, challenge purpose, target transfer, expiry, retry count and one-time state.
9. The transfer service locks both account rows, repeats critical validations, calculates the daily total, debits and credits the accounts, writes two ledger entries, publishes completion events and commits.
10. The API returns a transfer reference and receipt.
11. The sender and recipient receive database notifications.

**Alternative flows and exceptions:**

- Insufficient funds, frozen accounts, different currencies or an exceeded limit cause the transfer to be rejected.
- Reusing an idempotency key with a different payload causes a conflict.
- Replaying a completed transfer does not move money again.
- An expired challenge is rejected. The transfer remains marked as requiring verification.
- A replaced challenge invalidates the previous email link.
- Database failure rolls back the balance updates and ledger writes together.

**Postconditions:** Either no transfer movement occurs, or both account balances and matching ledger entries are committed in one database transaction.

## 5. User stories and acceptance criteria

| ID | User story | Acceptance criteria |
|---|---|---|
| US-01 | As a customer, I want to register with my email so that I can apply for a FINN account. | Registration creates a pending record and rejects duplicate email addresses. |
| US-02 | As a customer, I want to verify my email so that FINN knows I control the address. | A valid Firebase ID token for the registered email is required. |
| US-03 | As an administrator, I want to approve verified registrations so that eligible customers can start using accounts. | Approval of a verified pending user creates an active account. |
| US-04 | As a customer, I want to view my balance so that I can understand my available funds. | Only accounts owned by the signed-in customer are returned. |
| US-05 | As a customer, I want to transfer funds internally so that another FINN customer can receive them. | Source and destination are active, distinct and use the same currency. |
| US-06 | As a customer, I want high-risk transfers to require fresh email proof so that a stolen session alone is not enough. | The backend verifies Firebase identity and the one-use FINN challenge. |
| US-07 | As a customer, I want to save beneficiaries so that I can avoid re-entering account numbers. | Adding a beneficiary requires email verification and duplicate entries are rejected. |
| US-08 | As a customer, I want to download a statement so that I can review or store my activity. | The CSV contains only entries for an account owned by the customer. |
| US-09 | As an administrator, I want to freeze an account so that it cannot be used for transfers. | Frozen accounts fail both source and destination transfer validation. |
| US-10 | As an administrator, I want to inspect the audit chain and reconciliation so that I can check the integrity of banking activity. | The audit verifier reports chain integrity and reconciliation reports account-to-ledger equality. |
| US-11 | As a customer, I want FINN AI to explain my own balances and recent activity so that I can understand my account data. | The assistant receives only my masked data, stores my conversation under my user ID and cannot initiate or approve financial actions. |

## 6. Authorization summary

| Operation | Anonymous | Customer | Administrator |
|---|---:|---:|---:|
| Register | Yes | Yes | Yes |
| Verify email | Yes | Yes | Yes |
| View own accounts | No | Yes | Yes |
| Prepare or confirm own transfer | No | Yes | Only through a customer account |
| Manage own beneficiaries | No | Yes | Only through a customer account |
| Ask read only FINN AI | No | Yes | Only through a customer account |
| Approve or reject a customer | No | No | Yes |
| Freeze or unfreeze accounts | No | No | Yes |
| Change global limits | No | No | Yes |
| Review audit and reconciliation | No | No | Yes |

All authorization decisions are enforced by the backend. Hiding a React link is not an authorization control.
