# EBRMS — Requirements and System Design

**Phase:** 2 — Requirements and system design
**Status:** Draft for student review. The pricing rule is confirmed (Option A — proportional). The UML diagrams still await student review and verification.
**Related documents:** `00_PROJECT_OVERVIEW.md`, `06_UML_DIAGRAMS.md`

> This document is an AI-assisted draft. The student must review, understand, and verify every requirement, use case, diagram, and design decision before the project report or presentation claims them.

---

## 1. Scope

EBRMS is a web application for renting electric bicycles. It supports three roles:

1. **Customer** — self-registers, signs in, finds available bicycles, starts and ends rentals, views rental/payment history, and manages a profile.
2. **Administrator** — manages users, bicycles, stations, rentals, payments, maintenance, and dashboard information.
3. **Maintenance Staff** — views assigned maintenance tasks, reports bicycle problems, updates task status, and views maintenance history.

### In scope

- Shared login page with role-based redirect.
- Customer self-registration.
- Administrator-managed maintenance-staff accounts.
- Bicycle and station management.
- Rental start and return with simulated QR unlocking.
- Rental fee calculation and simulated payment.
- Rental and payment history.
- Maintenance task workflow.
- Dashboard summaries.
- REST API with JSON and Swagger/OpenAPI documentation.
- MySQL 8.4 persistence.

### Out of scope

- Real payment gateways (Alipay, WeChat Pay).
- Real GPS, IoT devices, or physical QR locks.
- Native mobile applications.
- Docker, React, Vue, Angular, MongoDB, Redis, Python.
- Node.js application code or Node.js project dependencies.

---

## 2. Roles and permissions

| Capability | Customer | Administrator | Maintenance Staff |
|---|:---:|:---:|:---:|
| Self-register as customer | Yes | No (seeded account) | No |
| Shared login | Yes | Yes | Yes |
| View/edit own profile | Yes | Yes | Yes |
| View available bicycles and stations | Yes | Yes | Yes |
| Start a rental | Yes | No | No |
| Return own rental | Yes | No | No |
| View own rental/payment history | Yes | Yes (all) | No |
| Manage customers | No | Yes | No |
| Create maintenance-staff accounts | No | Yes | No |
| Manage bicycles and stations | No | Yes | No |
| View all rentals and payments | No | Yes | No |
| View dashboard/reports | No | Yes | No |
| View/manage rental pricing | No | Yes | No |
| View assigned maintenance tasks | No | Yes (all) | Yes (assigned) |
| Report a bicycle problem | No | Yes | Yes |
| Update maintenance task status | No | Yes | Yes (assigned) |
| View maintenance history | No | Yes (all) | Yes (own) |

**Important:** public administrator registration is forbidden. Administrator accounts are initialized securely outside public registration. Administrators create maintenance-staff accounts.

---

## 3. Functional requirements

### 3.1 Shared and authentication

| ID | Requirement |
|---|---|
| FR-S1 | The system shall provide a shared login page for all roles. |
| FR-S2 | After login, the system shall redirect users according to their role. |
| FR-S3 | The system shall authenticate users with a username and password and issue a JWT access token. |
| FR-S4 | The system shall hash passwords with BCrypt; plain-text passwords must never be stored. |
| FR-S5 | The system shall expose a public health endpoint. |
| FR-S6 | The system shall expose OpenAPI documentation and Swagger UI. |
| FR-S7 | The system shall return consistent JSON error responses. |

### 3.2 Customer

| ID | Requirement |
|---|---|
| FR-C1 | A customer shall self-register with a unique username, unique email, full name, phone, and password. |
| FR-C2 | A customer shall log in and receive a JWT. |
| FR-C3 | A customer shall view available bicycles, optionally filtered by station. |
| FR-C4 | A customer shall view registered stations. |
| FR-C5 | A customer shall start a rental only for an available bicycle. |
| FR-C6 | The start-rental flow shall simulate QR unlocking. |
| FR-C7 | A customer shall return an active rental to any registered active station. |
| FR-C8 | A customer shall view their rental history. |
| FR-C9 | A customer shall view their payment history. |
| FR-C10 | A customer shall view and update their own profile. |
| FR-C11 | A customer shall not be able to rent a bicycle that is rented, under maintenance, or unavailable. |
| FR-C12 | A rental shall capture the active pricing configuration when it starts, and its final fee shall be calculated from that captured snapshot. |

### 3.3 Administrator

| ID | Requirement |
|---|---|
| FR-A1 | An administrator shall view and manage customer accounts. |
| FR-A2 | An administrator shall create maintenance-staff accounts. |
| FR-A3 | An administrator shall manage bicycle records and their status. |
| FR-A4 | An administrator shall manage station records and their status. |
| FR-A5 | An administrator shall view all rentals and payments. |
| FR-A6 | An administrator shall view and manage maintenance tasks, including assignment. |
| FR-A7 | An administrator shall view dashboard summary information. |
| FR-A8 | Public registration of administrator accounts shall not exist. |
| FR-A9 | An administrator shall view the current active pricing configuration. |
| FR-A10 | An administrator shall update the base price, base duration, minimum charge, and minimum-charge enabled flag. |
| FR-A11 | An administrator shall save and activate a new pricing configuration. |
| FR-A12 | An administrator shall view the effective date/time and creator of each pricing configuration. |
| FR-A13 | An administrator shall view the pricing change history. |
| FR-A14 | The system shall preserve pricing history and prevent editing or deleting previous configurations through application operations. |
| FR-A15 | Only administrators shall access pricing management; customers and maintenance staff shall receive HTTP 403. |

### 3.4 Maintenance staff

| ID | Requirement |
|---|---|
| FR-M1 | A maintenance staff member shall log in through the shared login page. |
| FR-M2 | A maintenance staff member shall view tasks assigned to them. |
| FR-M3 | A maintenance staff member shall report a bicycle problem. |
| FR-M4 | A maintenance staff member shall update the status of an assigned task. |
| FR-M5 | A maintenance staff member shall view their maintenance history. |
| FR-M6 | A maintenance staff member shall view and update their own profile. |

---

## 4. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | **Security:** JWT authentication, role-based authorization, BCrypt password hashing, ownership checks, and no secrets in Git. |
| NFR-2 | **Validation:** all request bodies and path/query parameters shall be validated with Bean Validation and clear error messages. |
| NFR-3 | **Data integrity:** foreign keys, transactions, and database constraints shall protect rental and payment consistency. |
| NFR-4 | **Concurrency:** two customers must never rent the same bicycle at the same time. Rental start shall lock the active pricing row (shared) and the bicycle row (exclusive) inside one transaction. |
| NFR-5 | **Performance:** normal single-record API operations should respond within 500 ms on the local development machine; dashboard queries within 1 second. |
| NFR-6 | **Usability:** the UI shall use a green-and-white theme, a left sidebar, and a top navigation bar; pages shall be usable on a typical laptop screen. |
| NFR-7 | **Maintainability:** layered architecture (controller → service → repository), consistent naming, and small focused classes. |
| NFR-8 | **Testability:** core business rules (rental availability, concurrency, fee calculation, authorization) shall have automated tests. |
| NFR-9 | **Compatibility:** Java 21, Spring Boot 3.5.x, Maven, MySQL 8.4 LTS, and current Chrome/Edge/Firefox browsers. |
| NFR-10 | **Observability:** application startup, errors, and important business events shall be logged without logging passwords or tokens. |
| NFR-11 | **Documentation:** API contracts shall be visible through Swagger/OpenAPI and kept consistent with the implementation. |
| NFR-12 | **Monetary safety:** pricing and fees shall use `BigDecimal` with explicit scale and `RoundingMode.HALF_UP`; floating-point types shall never be used for money. |
| NFR-13 | **Auditability:** pricing configurations shall be immutable historical records, and each rental shall store a snapshot of the pricing used to calculate its fee. |

---

## 5. Business rules

| ID | Rule |
|---|---|
| BR-1 | Only customers may self-register; public administrator registration is forbidden. |
| BR-2 | Administrators create maintenance-staff accounts. |
| BR-3 | A bicycle has one of four states: `AVAILABLE`, `RENTED`, `MAINTENANCE`, `UNAVAILABLE`. |
| BR-4 | A rental may start only when the bicycle state is `AVAILABLE`. |
| BR-5 | Rental start must be atomic: capture the active pricing snapshot, lock the bicycle row, re-check availability, set `RENTED`, and create the rental in one transaction. |
| BR-6 | A customer may return a bicycle to any registered active station. |
| BR-7 | A return records the return station and the end time. |
| BR-8 | A return calculates the rental fee and creates a payment record. |
| BR-9 | QR unlocking and payment are simulated; no real hardware or payment gateway is used. |
| BR-10 | Rental history and payment history must be preserved; bicycles and users are deactivated rather than physically deleted when history exists. |
| BR-11 | Only the rental owner or an administrator may view a specific rental/payment. |
| BR-12 | Maintenance staff may update only tasks assigned to them; administrators may update any task. |
| BR-13 | The confirmed default pricing is 2.00 RMB per 1800 seconds, with a 2.00 RMB minimum, proportional calculation, and HALF_UP rounding to two decimals. |
| BR-14 | Pricing values are administrator-configurable and are not permanent hardcoded rules. |
| BR-15 | Only administrators may view or change pricing; customers and maintenance staff cannot. |
| BR-16 | A pricing change creates a new immutable configuration and preserves all previous configurations. Amounts and historical records are never overwritten or deleted. During activation, only `active` and `effective_to` of the previous row may change. |
| BR-17 | Each rental captures the pricing configuration and values that were active when the rental started. |
| BR-18 | A pricing change applies only to rentals started after the new configuration becomes effective; active rentals keep their captured pricing. |
| BR-19 | The system must reject zero or negative base prices, zero or negative base durations, negative minimum charges, invalid currencies, and unsupported rounding modes. |
| BR-20 | Only one pricing configuration may be active at a time. Activation and rental-start snapshot capture must be transactionally consistent. |
| BR-21 | The stored currency code is `CNY` (ISO 4217); the user-facing display label is `RMB`. |

---

## 6. Pricing rule and pricing management (CONFIRMED)

### 6.1 Initial default configuration

| Setting | Default value |
|---|---|
| Base price | 2.00 RMB |
| Base duration | 30 minutes (1800 seconds) |
| Minimum charge | 2.00 RMB |
| Minimum charge enabled | Yes |
| Currency (stored) | CNY (ISO 4217) |
| Currency label (display) | RMB |
| Rounding | HALF_UP, 2 decimal places |
| Activation | Immediate, by an administrator |

The defaults are seeded as the first active pricing configuration. They are initial defaults, not permanent hardcoded business rules.

All RMB amounts in this document are user-facing display values; the stored currency code is `CNY`.

### 6.2 Fee formula (Option A — proportional)

```
durationSeconds = endTime - startTime in seconds
proportionalFee = basePrice × durationSeconds / baseDurationSeconds
roundedProportionalFee = proportionalFee rounded HALF_UP to 2 decimals
fee = minimumChargeEnabled
        ? max(minimumCharge, roundedProportionalFee)
        : roundedProportionalFee
fee = fee set to scale 2
```

Rounding the proportional fee before applying the minimum keeps both values at the same scale. Because the minimum charge also has at most two decimals, the result is the same as rounding after the maximum, but this order is explicit and easier to test.

- Use `BigDecimal` for all monetary values; never use `double` or `float`.
- Perform the division with an intermediate scale (for example, 6 decimal places) and `HALF_UP`, then round the final fee to 2 decimals. This avoids `ArithmeticException` for non-terminating divisions.
- Store the final fee as `DECIMAL(10,2)`.
- The rental duration is positive; a return at the same instant is not expected.

**Examples with the default configuration:**

| Duration | Calculation | Fee |
|---|---|---|
| 1 minute | 0.066… → minimum | 2.00 |
| 30 minutes | 2.00 | 2.00 |
| 31 minutes | 2.066… → 2.07 | 2.07 |
| 60 minutes | 4.00 | 4.00 |
| 90 minutes | 6.00 | 6.00 |
| 91 minutes | 6.066… → 6.07 | 6.07 |

If the minimum charge is disabled, the 1-minute example is 0.07 RMB (the proportional fee); the 2.00 RMB floor is not applied.

### 6.3 Administrator-configurable pricing

Administrators can create and activate a new pricing configuration with:

- base price amount;
- base duration in seconds;
- minimum charge amount;
- minimum-charge enabled flag;
- currency code (only `CNY` is supported; the UI displays `RMB`);
- rounding mode (only `HALF_UP` is supported).

The system records the administrator who created the configuration and the effective date/time. Activation is immediate; future-dated scheduling is not part of this prototype.

### 6.4 Validation rules

| Field | Rule |
|---|---|
| Base price | `> 0`, scale ≤ 2 |
| Base duration seconds | `> 0` |
| Minimum charge | `>= 0`, scale ≤ 2 |
| Currency | exactly `CNY` (displayed as `RMB`) |
| Rounding mode | exactly `HALF_UP` |
| Minimum-charge enabled | boolean |
| Effective time | generated by the server, never accepted from the client |
| Creator | taken from the authenticated administrator |

Reject invalid values with HTTP 400 and field-level errors.

### 6.5 Pricing history and rental snapshots

- `pricing_configs` is append-only. Each change inserts a new row and marks the previous active row as superseded by setting `active = false` and `effective_to = now`.
- The **only** permitted update to an existing pricing row occurs during activation: `active` may change from `true` to `false`, and `effective_to` may be set once. No application operation may change `base_price`, `base_duration_seconds`, `minimum_charge`, `minimum_charge_enabled`, `currency`, `rounding_mode`, `effective_from`, `created_by`, or `created_at`.
- No application operation may delete a pricing configuration. The pricing API exposes only `GET current`, `GET history`, and `POST` to activate a new configuration; there is no `PUT` or `DELETE` endpoint.
- The repository layer must not expose generic update or delete methods for pricing history. It should expose read queries, an insert for a new configuration, and one narrow deactivation operation used only by `PricingService.activate`.
- `rentals.pricing_config_id` uses `ON DELETE RESTRICT`, so a configuration referenced by a rental cannot be deleted.
- Amounts and historical rows are never overwritten or deleted.
- When a rental starts, the system copies the active configuration's values into the rental row and stores `pricing_config_id`.
- The snapshot is complete: it includes `pricing_config_id`, `pricing_base_price`, `pricing_base_duration_seconds`, `pricing_minimum_charge`, `pricing_minimum_charge_enabled`, `pricing_currency`, `pricing_rounding_mode`, and `pricing_effective_from`. These are every field used by the fee formula. If any of them is missing, the snapshot is incomplete.
- All snapshot columns are `NOT NULL` in the database, so a rental cannot be inserted with a partial snapshot.
- The snapshot is written in the same transaction as the rental row; a failure rolls back both the rental and its snapshot.
- A rental's fee is always calculated from its captured snapshot, even if the administrator changes pricing before the rental ends. The return flow must never read the current active configuration to calculate an existing rental's fee.
- The new configuration applies only to rentals that start after activation commits.
- For this design, a rental is considered started when its rental-start transaction acquires the shared pricing lock and inserts the rental row. Requests still waiting when activation commits use the new configuration.
- Optional database hardening: a `BEFORE UPDATE` trigger may reject changes to immutable pricing columns, and a `BEFORE DELETE` trigger may reject deletions. This is defence in depth; the application-layer rules above are mandatory regardless.

### 6.6 Concurrency

- Pricing activation runs in a transaction and locks the active pricing row with `PESSIMISTIC_WRITE`.
- The lock is taken through the unique `active_marker` index (`active_marker = 1`), not through the non-unique `active` index. Phase 5 testing showed that locking the non-unique index can deadlock under concurrent activation.
- Rental start runs in a transaction, reads the active pricing row with `PESSIMISTIC_READ` (shared lock), and snapshots the values before creating the rental.
- Lock order is: pricing configuration first, then bicycle. This prevents a rental from reading a configuration that is being replaced and prevents deadlocks between the two operations.
- A database unique constraint on the active marker (or an equivalent service-level lock) ensures at most one active configuration.
- If no active configuration exists, rental start must fail closed and must not create a rental without a snapshot. The initial configuration must be seeded before the application accepts rental requests.

---

## 7. Detailed use cases

### UC-01 — Customer registration and login

- **Actor:** Customer
- **Goal:** Create an account and sign in.
- **Preconditions:** The customer is not logged in.
- **Main flow:**
  1. Customer opens the registration page.
  2. Customer enters username, email, full name, phone, and password.
  3. System validates the fields and checks uniqueness of username and email.
  4. System hashes the password and saves the user with role `CUSTOMER`.
  5. Customer signs in with username and password.
  6. System returns a JWT and redirects to the customer dashboard.
- **Alternate flows:**
  - Duplicate username or email → HTTP 409 with a clear message.
  - Invalid input → HTTP 400 with field errors.
  - Wrong username/password → HTTP 401.
- **Postconditions:** A customer account exists and the customer is authenticated.

### UC-02 — Customer starts a rental

- **Actor:** Customer
- **Goal:** Rent an available bicycle.
- **Preconditions:** Customer is authenticated; the bicycle is `AVAILABLE`.
- **Main flow:**
  1. Customer browses available bicycles, optionally by station.
  2. Customer selects a bicycle and chooses “Unlock”.
  3. System simulates QR unlocking.
  4. Frontend sends `POST /api/rentals` with the bicycle ID.
  5. System begins a transaction, reads the active pricing configuration with a shared lock, and captures a pricing snapshot.
  6. System locks the bicycle row.
  7. System re-checks that the bicycle is still `AVAILABLE`.
  8. System sets the bicycle to `RENTED` and creates an `ACTIVE` rental with the pricing snapshot.
  9. System commits and returns the rental details.
- **Alternate flows:**
  - Bicycle no longer available → HTTP 409.
  - Bicycle in `MAINTENANCE` or `UNAVAILABLE` → HTTP 409.
  - Concurrent request loses the lock or sees `RENTED` → HTTP 409.
  - Not authenticated → HTTP 401.
- **Postconditions:** Rental is `ACTIVE`; bicycle is `RENTED`; only one customer owns the rental.

### UC-03 — Customer returns a bicycle and pays

- **Actor:** Customer
- **Goal:** End the rental, return the bicycle, and create a simulated payment.
- **Preconditions:** Customer owns an `ACTIVE` rental.
- **Main flow:**
  1. Customer selects a return station.
  2. Frontend sends `POST /api/rentals/{id}/return`.
  3. System begins a transaction and locks the rental, bicycle, and station rows.
  4. System verifies the rental belongs to the customer and is `ACTIVE`.
  5. System records end time and return station.
  6. System calculates duration and fee using the rental's captured pricing snapshot.
  7. System sets the rental to `COMPLETED` and stores the total fee.
  8. System sets the bicycle to `AVAILABLE` at the return station.
  9. System creates a `PAID` simulated payment.
  10. System commits and returns the fee and payment details.
- **Alternate flows:**
  - Rental not found or not owned by the customer → HTTP 404/403.
  - Rental already completed → HTTP 409.
  - Return station inactive or missing → HTTP 400/404.
  - Any failure → transaction rollback.
- **Postconditions:** Rental is `COMPLETED`; payment is `PAID`; bicycle is `AVAILABLE` at the return station.

### UC-04 — Administrator manages bicycles and stations

- **Actor:** Administrator
- **Goal:** Maintain the bicycle and station catalogue.
- **Preconditions:** Administrator is authenticated.
- **Main flow:**
  1. Administrator opens the Bicycles or Stations page.
  2. Administrator creates or edits a record.
  3. System validates uniqueness and references.
  4. System saves the record and updates timestamps.
  5. Administrator changes a bicycle status when needed.
- **Alternate flows:**
  - Duplicate bicycle code or station name → HTTP 409.
  - Invalid station reference → HTTP 400.
  - Unauthorized role → HTTP 403.
- **Postconditions:** Catalogue is updated and visible to customers.

### UC-05 — Maintenance staff handles an assigned task

- **Actor:** Maintenance Staff
- **Goal:** Report and resolve a bicycle problem.
- **Preconditions:** Staff is authenticated.
- **Main flow:**
  1. Staff opens “Report Problem” and selects a bicycle with a description and priority.
  2. System creates a maintenance task with status `OPEN`.
  3. Administrator assigns the task to a staff member (or it is assigned at creation).
  4. Staff views assigned tasks and sets the task to `IN_PROGRESS`.
  5. Staff adds resolution notes and sets the task to `RESOLVED`.
  6. System records the resolution time and updates the bicycle to `AVAILABLE` if no other open tasks exist.
- **Alternate flows:**
  - Staff tries to update a task not assigned to them → HTTP 403.
  - Invalid status transition → HTTP 409.
- **Postconditions:** Task is resolved; history is preserved; bicycle availability is restored when appropriate.

### UC-06 — Administrator manages rental pricing

- **Actor:** Administrator
- **Goal:** View the current pricing and activate a new pricing configuration without affecting active rentals.
- **Preconditions:** Administrator is authenticated.
- **Main flow:**
  1. Administrator opens the Pricing page in the admin dashboard.
  2. System displays the current active configuration and its effective date/time.
  3. Administrator enters a new base price, base duration, minimum charge, minimum-charge enabled flag, currency, and rounding mode.
  4. System validates all values.
  5. System begins a transaction and locks the current active pricing row.
  6. System marks the current configuration inactive with an `effective_to` timestamp.
  7. System inserts a new active configuration with `effective_from = now` and the administrator's ID.
  8. System commits and returns the new configuration.
  9. Administrator may open Pricing History to view previous configurations and their creators.
- **Alternate flows:**
  - Invalid price, duration, minimum charge, currency, or rounding mode → HTTP 400.
  - Non-administrator attempts to change pricing → HTTP 403.
  - Concurrent activation request → serialized by the lock; the later request creates the next configuration.
- **Postconditions:** A new pricing configuration is active. Existing rentals keep their captured pricing snapshot. Previous configurations remain in history.

---

## 8. User stories and acceptance criteria

### US-01 — Customer self-registration

**As a** customer, **I want** to create an account myself **so that** I can rent bicycles.

- **Given** I am on the registration page,
- **When** I submit a unique username, unique email, full name, phone, and valid password,
- **Then** the system creates a `CUSTOMER` account and allows me to log in.

### US-02 — Shared login and role redirect

**As a** user, **I want** one login page **so that** I am redirected to the correct dashboard.

- **Given** valid credentials for a customer, administrator, or maintenance staff,
- **When** I log in,
- **Then** the system returns a JWT and redirects me to the dashboard for my role.

### US-03 — View available bicycles by station

**As a** customer, **I want** to see available bicycles by station **so that** I can choose one nearby.

- **Given** I am logged in,
- **When** I select a station,
- **Then** I see only bicycles with status `AVAILABLE` at that station.

### US-04 — Start a rental safely

**As a** customer, **I want** to start a rental **so that** I can use a bicycle.

- **Given** a bicycle is `AVAILABLE`,
- **When** I start a rental,
- **Then** the bicycle becomes `RENTED` and an `ACTIVE` rental is created for me.

- **Given** two customers try to rent the same bicycle at the same time,
- **When** both requests are processed,
- **Then** exactly one request succeeds and the other receives HTTP 409.

### US-05 — Return to any station and pay

**As a** customer, **I want** to return the bicycle to any station **so that** I can end my trip conveniently.

- **Given** I have an `ACTIVE` rental,
- **When** I return the bicycle to an active station,
- **Then** the rental is completed, the fee is calculated, and a `PAID` simulated payment is created.

### US-06 — View history

**As a** customer, **I want** to view my rentals and payments **so that** I can track my usage and spending.

- **Given** I am logged in,
- **When** I open My Rentals or Payment History,
- **Then** I see only my own records, newest first.

### US-07 — Administrator creates maintenance staff

**As an** administrator, **I want** to create maintenance-staff accounts **so that** staff can handle repairs.

- **Given** I am logged in as an administrator,
- **When** I create a maintenance-staff account,
- **Then** the account has role `MAINTENANCE_STAFF` and can log in.

- **Given** I am not an administrator,
- **When** I try to create a maintenance-staff account,
- **Then** the system returns HTTP 403.

### US-08 — Administrator manages the catalogue

**As an** administrator, **I want** to manage bicycles and stations **so that** the catalogue stays accurate.

- **Given** I am logged in as an administrator,
- **When** I create or update a bicycle or station,
- **Then** the change is saved and visible to customers.

### US-09 — Maintenance task updates

**As a** maintenance staff member, **I want** to update my assigned tasks **so that** repairs are tracked.

- **Given** a task is assigned to me,
- **When** I change its status to `IN_PROGRESS` or `RESOLVED` with notes,
- **Then** the change is saved and appears in maintenance history.

### US-10 — Dashboard summary

**As an** administrator, **I want** a dashboard summary **so that** I can monitor the system.

- **Given** I am logged in as an administrator,
- **When** I open the dashboard,
- **Then** I see counts for users, bicycles by status, active rentals, payments, and open maintenance tasks.

### US-11 — View current pricing

**As an** administrator, **I want** to view the current pricing configuration **so that** I know what customers are charged.

- **Given** I am logged in as an administrator,
- **When** I open the Pricing page,
- **Then** I see the active base price, base duration, minimum charge, minimum-charge enabled flag, currency, rounding mode, effective date/time, and creator.

### US-12 — Change pricing

**As an** administrator, **I want** to activate a new pricing configuration **so that** the system uses updated prices.

- **Given** I am logged in as an administrator and enter valid pricing values,
- **When** I save and activate the configuration,
- **Then** the new configuration becomes active and the previous one is preserved in history.

- **Given** I enter a zero or negative price, zero or negative duration, negative minimum charge, invalid currency, or unsupported rounding mode,
- **When** I try to save,
- **Then** the system rejects the change with HTTP 400 and field-level errors.

### US-13 — Existing rentals are protected

**As an** administrator, **I want** active rentals to keep their original price **so that** customers are not charged unexpectedly.

- **Given** a rental is active with a captured pricing snapshot,
- **When** I activate a new pricing configuration,
- **Then** the active rental's fee is still calculated from its captured snapshot, and only rentals started after activation use the new configuration.

### US-14 — Pricing history audit

**As an** administrator, **I want** to view pricing change history **so that** I can explain past charges.

- **Given** pricing has been changed one or more times,
- **When** I open Pricing History,
- **Then** I see each configuration with its values, effective period, creator, and creation time, newest first.

### US-15 — Enable or disable the minimum charge

**As an** administrator, **I want** to enable or disable the minimum charge **so that** pricing can match the rental policy.

- **Given** I am editing pricing,
- **When** I disable the minimum charge and save valid values,
- **Then** new rentals use the proportional fee without applying the minimum, while the stored minimum amount is retained for history.

---

## 9. Database design

### 9.1 Entities

#### `users`

| Column | Type | Constraints |
|---|---|---|
| `id` | `BIGINT` | PK, auto-increment |
| `username` | `VARCHAR(50)` | NOT NULL, UNIQUE |
| `email` | `VARCHAR(255)` | NOT NULL, UNIQUE |
| `password_hash` | `VARCHAR(255)` | NOT NULL |
| `full_name` | `VARCHAR(100)` | NOT NULL |
| `phone` | `VARCHAR(20)` | NOT NULL |
| `role` | `VARCHAR(30)` | NOT NULL: `CUSTOMER`, `ADMIN`, `MAINTENANCE_STAFF` |
| `status` | `VARCHAR(20)` | NOT NULL: `ACTIVE`, `DISABLED` |
| `created_at` | `DATETIME(6)` | NOT NULL |
| `updated_at` | `DATETIME(6)` | NOT NULL |

#### `stations`

| Column | Type | Constraints |
|---|---|---|
| `id` | `BIGINT` | PK, auto-increment |
| `name` | `VARCHAR(100)` | NOT NULL, UNIQUE |
| `address` | `VARCHAR(255)` | NOT NULL |
| `capacity` | `INT` | NOT NULL, > 0 |
| `status` | `VARCHAR(20)` | NOT NULL: `ACTIVE`, `INACTIVE` |
| `created_at` | `DATETIME(6)` | NOT NULL |
| `updated_at` | `DATETIME(6)` | NOT NULL |

#### `bicycles`

| Column | Type | Constraints |
|---|---|---|
| `id` | `BIGINT` | PK, auto-increment |
| `code` | `VARCHAR(50)` | NOT NULL, UNIQUE |
| `model` | `VARCHAR(100)` | NOT NULL |
| `station_id` | `BIGINT` | FK → `stations.id`, NOT NULL |
| `status` | `VARCHAR(20)` | NOT NULL: `AVAILABLE`, `RENTED`, `MAINTENANCE`, `UNAVAILABLE` |
| `created_at` | `DATETIME(6)` | NOT NULL |
| `updated_at` | `DATETIME(6)` | NOT NULL |

#### `rentals`

| Column | Type | Constraints |
|---|---|---|
| `id` | `BIGINT` | PK, auto-increment |
| `customer_id` | `BIGINT` | FK → `users.id`, NOT NULL |
| `bicycle_id` | `BIGINT` | FK → `bicycles.id`, NOT NULL |
| `start_station_id` | `BIGINT` | FK → `stations.id`, NOT NULL |
| `end_station_id` | `BIGINT` | FK → `stations.id`, nullable |
| `start_time` | `DATETIME(6)` | NOT NULL |
| `end_time` | `DATETIME(6)` | nullable |
| `duration_minutes` | `INT` | nullable |
| `status` | `VARCHAR(20)` | NOT NULL: `ACTIVE`, `COMPLETED` |
| `total_fee` | `DECIMAL(10,2)` | nullable |
| `pricing_config_id` | `BIGINT` | FK → `pricing_configs.id`, NOT NULL, ON DELETE RESTRICT |
| `pricing_base_price` | `DECIMAL(10,2)` | NOT NULL, snapshot |
| `pricing_base_duration_seconds` | `INT` | NOT NULL, snapshot |
| `pricing_minimum_charge` | `DECIMAL(10,2)` | NOT NULL, snapshot |
| `pricing_minimum_charge_enabled` | `BOOLEAN` | NOT NULL, snapshot |
| `pricing_currency` | `VARCHAR(3)` | NOT NULL, snapshot (`CNY`) |
| `pricing_rounding_mode` | `VARCHAR(20)` | NOT NULL, snapshot |
| `pricing_effective_from` | `DATETIME(6)` | NOT NULL, snapshot |
| `created_at` | `DATETIME(6)` | NOT NULL |
| `updated_at` | `DATETIME(6)` | NOT NULL |

#### `payments`

| Column | Type | Constraints |
|---|---|---|
| `id` | `BIGINT` | PK, auto-increment |
| `rental_id` | `BIGINT` | FK → `rentals.id`, NOT NULL, UNIQUE |
| `customer_id` | `BIGINT` | FK → `users.id`, NOT NULL |
| `amount` | `DECIMAL(10,2)` | NOT NULL |
| `method` | `VARCHAR(20)` | NOT NULL: `SIMULATED` |
| `status` | `VARCHAR(20)` | NOT NULL: `PAID`, `FAILED` |
| `paid_at` | `DATETIME(6)` | NOT NULL |
| `created_at` | `DATETIME(6)` | NOT NULL |

#### `pricing_configs`

| Column | Type | Constraints |
|---|---|---|
| `id` | `BIGINT` | PK, auto-increment |
| `base_price` | `DECIMAL(10,2)` | NOT NULL, > 0 |
| `base_duration_seconds` | `INT` | NOT NULL, > 0 |
| `minimum_charge` | `DECIMAL(10,2)` | NOT NULL, >= 0 |
| `minimum_charge_enabled` | `BOOLEAN` | NOT NULL |
| `currency` | `VARCHAR(3)` | NOT NULL, only `CNY` (displayed as `RMB`) |
| `rounding_mode` | `VARCHAR(20)` | NOT NULL, only `HALF_UP` |
| `active` | `BOOLEAN` | NOT NULL |
| `active_marker` | `TINYINT` | generated: `1` when active, `NULL` otherwise; UNIQUE |
| `effective_from` | `DATETIME(6)` | NOT NULL |
| `effective_to` | `DATETIME(6)` | nullable |
| `created_by` | `BIGINT` | FK → `users.id`, NOT NULL, ON DELETE RESTRICT |
| `created_at` | `DATETIME(6)` | NOT NULL |

**MySQL enforcement of a single active configuration:**

Add a stored generated column and a unique index:

```sql
active_marker TINYINT GENERATED ALWAYS AS (CASE WHEN active = 1 THEN 1 ELSE NULL END) STORED,
UNIQUE KEY uk_pricing_configs_single_active (active_marker)
```

MySQL unique indexes allow multiple `NULL` values but only one value of `1`. Therefore the table may contain many inactive rows and at most one active row. This is enforced by the database even if application logic is wrong.

Activation order is mandatory:

1. Lock the current active row with `SELECT ... FOR UPDATE`.
2. Set the old row to `active = false` and `effective_to = now` (its `active_marker` becomes `NULL`).
3. Insert the new row with `active = true` and `effective_from = now` (its `active_marker` becomes `1`).
4. Commit.

If the old row were left active, step 3 would fail the unique constraint. If two activations race, one waits on the row lock; if both somehow reach the insert, the unique constraint rejects the second and the transaction must roll back or retry. The first active configuration must be seeded before the application accepts pricing changes; concurrent seed attempts are also stopped by the unique constraint.

The JPA entity should map `active_marker` as read-only or omit it; MySQL maintains the generated value.

#### `maintenance_tasks`

| Column | Type | Constraints |
|---|---|---|
| `id` | `BIGINT` | PK, auto-increment |
| `bicycle_id` | `BIGINT` | FK → `bicycles.id`, NOT NULL |
| `assigned_staff_id` | `BIGINT` | FK → `users.id`, nullable |
| `reported_by_id` | `BIGINT` | FK → `users.id`, NOT NULL |
| `description` | `TEXT` | NOT NULL |
| `priority` | `VARCHAR(20)` | NOT NULL: `LOW`, `MEDIUM`, `HIGH` |
| `status` | `VARCHAR(20)` | NOT NULL: `OPEN`, `IN_PROGRESS`, `RESOLVED` |
| `resolution_notes` | `TEXT` | nullable |
| `created_at` | `DATETIME(6)` | NOT NULL |
| `updated_at` | `DATETIME(6)` | NOT NULL |
| `resolved_at` | `DATETIME(6)` | nullable |

### 9.2 Relationships

- `users` 1 → many `rentals` (customer).
- `users` 1 → many `maintenance_tasks` (assigned staff).
- `users` 1 → many `maintenance_tasks` (reported by).
- `stations` 1 → many `bicycles` (current station).
- `stations` 1 → many `rentals` (start station).
- `stations` 1 → many `rentals` (end station).
- `bicycles` 1 → many `rentals`.
- `bicycles` 1 → many `maintenance_tasks`.
- `rentals` 1 → 0..1 `payments`.
- `users` 1 → many `pricing_configs` (creator).
- `pricing_configs` 1 → many `rentals` (pricing applied to each rental).

### 9.3 Indexes

- `bicycles (station_id, status)`
- `rentals (customer_id, status)`
- `rentals (bicycle_id, status)`
- `payments (customer_id)`
- `maintenance_tasks (assigned_staff_id, status)`
- `maintenance_tasks (bicycle_id, status)`
- `pricing_configs (active)`
- `pricing_configs (active_marker)` UNIQUE
- `pricing_configs (effective_from)`
- `pricing_configs (created_by)`
- `rentals (pricing_config_id)`

### 9.4 Concurrency strategy

**Rental start** uses a single database transaction:

1. `SELECT ... FOR SHARE` on the active pricing configuration (JPA `PESSIMISTIC_READ`) and copy its values into the rental snapshot.
2. `SELECT ... FOR UPDATE` on the bicycle row (JPA `PESSIMISTIC_WRITE`).
3. Re-check `status == AVAILABLE`.
4. Set `status = RENTED`.
5. Insert the rental with `status = ACTIVE` and the captured pricing snapshot.
6. Commit.

If the bicycle row is locked or the status is no longer `AVAILABLE`, the request returns HTTP 409. This prevents two customers from renting the same bicycle concurrently.

**Pricing activation** uses a single database transaction:

1. `SELECT ... FOR UPDATE` on the current active pricing row (JPA `PESSIMISTIC_WRITE`) using the unique `active_marker = 1` index.
2. Set the old row to `active = false` and `effective_to = now`.
3. Insert the new row with `active = true` and `effective_from = now`.
4. Commit.

Activation is one transaction: a rollback restores the old row as active. The unique active-marker constraint rejects a second active row even if application logic is incorrect.

**Consistency rule:** the shared lock on the active pricing row ensures a rental either sees the old configuration completely or the new configuration completely. Lock order is always pricing configuration first, then bicycle, so the two transactions cannot deadlock. Rentals that started before activation keep their snapshot; only later rentals use the new configuration.

The return flow locks the rental, bicycle, and station rows but never the pricing row. Because it does not participate in the pricing lock, it cannot form a lock cycle with pricing activation. The only flow that takes both pricing and bicycle locks is rental start, and it always takes pricing first.

### 9.5 JPA locking risks and transaction boundaries

The locking strategy above is a design intention, not an automatic guarantee. It must be implemented carefully and verified with concurrent integration tests.

| Risk | Why it matters | Required mitigation |
|---|---|---|
| Lock released before the rental is inserted | A read outside the transaction releases the shared lock immediately. | `RentalService.startRental` must be one read-write `@Transactional` method containing the pricing read, bicycle lock, and rental insert. |
| Self-invocation bypasses the Spring proxy | Calling a `@Transactional` method from another method in the same class does not start a new transaction. | Put the transactional boundary on the public service method called by the controller; do not call it internally. |
| Read-only transaction | `@Transactional(readOnly = true)` may prevent or skip locking. | Use a read-write transaction for rental start and pricing activation. |
| Checked exception does not roll back by default | A partial update could commit while the caller receives an error. | Use runtime exceptions for business failures or set `rollbackFor` explicitly; test rollback behavior. |
| Inconsistent lock order | Taking the bicycle lock before the pricing lock can deadlock with another flow. | Always lock pricing configuration first, then bicycle. Enforce this in code review and tests. |
| `PESSIMISTIC_READ` not actually emitted | JPA may not generate `FOR SHARE` if the query or transaction is wrong. | Enable SQL logging during tests and verify the generated SQL uses `FOR SHARE`; add an integration test with two threads. |
| No active pricing row | A shared lock on a missing row does not protect a concurrent seed/activation. | Seed exactly one active configuration before accepting requests. Treat a missing active configuration as a startup/configuration error. |
| Concurrent activation collision | Two administrators may activate at nearly the same time. | Lock the active row with `PESSIMISTIC_WRITE`; rely on the unique `active_marker` constraint as a second guarantee; catch the constraint violation and return a conflict or retry safely. |
| Lock timeout | A waiting request may hang or fail with an unclear error. | Configure a finite lock timeout and map `CannotAcquireLockException` / `PessimisticLockException` to a clear HTTP 409 or 503 response. |
| Long transaction holds the shared lock | A slow rental transaction blocks pricing activation. | Keep the transaction short; perform no external calls, file I/O, or slow work while holding the lock. |
| Isolation-level differences | MySQL default `REPEATABLE READ` and `READ COMMITTED` can behave differently for locks and snapshots. | Document and use the project's chosen isolation level; test on MySQL 8.4 with the real configuration. |
| Deadlock between flows | Any future code that locks rows in a different order can create a cycle. | Keep the global lock order documented; monitor and log deadlocks; add regression tests. |
| Return flow reads current pricing | A late pricing change would alter an existing rental's fee. | The return transaction must read the rental's snapshot and must not query the active pricing configuration. |
| DTO mapping inside the transaction | Extra work can extend lock duration. | Return the entity/DTO after the transaction commits; keep mapping short. |

**Transaction boundaries:**

- `RentalService.startRental(...)` — one read-write transaction: shared pricing read and snapshot, bicycle write lock, availability check, bicycle update, rental insert, commit.
- `PricingService.activate(...)` — one read-write transaction: active-row write lock, old row deactivation, new row insert, commit.
- `RentalService.returnBicycle(...)` — one read-write transaction: rental/bicycle/station locks, fee calculation from the rental snapshot, rental update, bicycle update, payment insert, commit.
- Controllers must not be transactional; they call one service method and map the response.

**Phase 5 verification:** two concurrent rental starts for the same bicycle, concurrent pricing activation, a return after a pricing change, and authorization/error scenarios were executed against MySQL 8.4.9 and passed. The concurrent-pricing test exposed a deadlock when locking the non-unique `active` index; the implementation now locks the unique `active_marker` index and the regression test passes.

---

## 10. REST API contracts

### 10.1 Conventions

- Base path: `/api`
- Content type: `application/json`
- Authentication: `Authorization: Bearer <JWT>` for protected endpoints.
- Dates: ISO-8601 (`2026-12-05T14:30:00`).
- Money: decimal numbers with two places (JSON number or string; choose one in implementation).
- HTTP status codes: 200 OK, 201 Created, 204 No Content, 400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found, 409 Conflict, 422 Unprocessable Entity.

### 10.2 Authentication and profile

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/api/auth/register` | Public | Customer self-registration |
| POST | `/api/auth/login` | Public | Shared login, returns JWT |
| GET | `/api/auth/me` | Authenticated | Current user profile |
| PUT | `/api/auth/me` | Authenticated | Update own profile |
| PUT | `/api/auth/me/password` | Authenticated | Change own password |

**Register request:**
```json
{
  "username": "ali",
  "email": "ali@example.com",
  "fullName": "Ali Hassan",
  "phone": "07701234567",
  "password": "StrongPass123"
}
```

**Login response:**
```json
{
  "token": "<jwt>",
  "tokenType": "Bearer",
  "expiresIn": 3600,
  "user": {
    "id": 1,
    "username": "ali",
    "fullName": "Ali Hassan",
    "role": "CUSTOMER"
  }
}
```

### 10.3 Stations and bicycles

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/api/stations` | Authenticated | List active stations |
| GET | `/api/stations/{id}` | Authenticated | Station details |
| GET | `/api/bicycles/available?stationId=` | Authenticated | Available bicycles, optional station filter |
| GET | `/api/bicycles/{id}` | Authenticated | Bicycle details |
| GET | `/api/admin/stations` | ADMIN | List all stations (including inactive) |
| POST | `/api/admin/stations` | ADMIN | Create station |
| PUT | `/api/admin/stations/{id}` | ADMIN | Update station |
| PATCH | `/api/admin/stations/{id}/status` | ADMIN | Activate/deactivate station |
| GET | `/api/admin/bicycles?status=&stationId=` | ADMIN | List all bicycles |
| POST | `/api/admin/bicycles` | ADMIN | Create bicycle |
| PUT | `/api/admin/bicycles/{id}` | ADMIN | Update bicycle |
| PATCH | `/api/admin/bicycles/{id}/status` | ADMIN | Change bicycle status |

### 10.4 Rentals and payments

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/api/rentals` | CUSTOMER | Start a rental |
| POST | `/api/rentals/{id}/return` | CUSTOMER (owner) | Return bicycle |
| GET | `/api/rentals/me` | CUSTOMER | Own rental history |
| GET | `/api/rentals/{id}` | Owner or ADMIN | Rental details |
| GET | `/api/payments/me` | CUSTOMER | Own payment history |
| GET | `/api/payments/{id}` | Owner or ADMIN | Payment details |
| GET | `/api/admin/rentals?status=&customerId=` | ADMIN | All rentals |
| GET | `/api/admin/payments` | ADMIN | All payments |

**Start rental request:**
```json
{ "bicycleId": 12 }
```

**Start rental response (201):**
```json
{
  "id": 501,
  "bicycleId": 12,
  "bicycleCode": "EB-0012",
  "startStationId": 3,
  "startTime": "2026-12-05T14:30:00",
  "status": "ACTIVE"
}
```

**Return request:**
```json
{ "returnStationId": 5 }
```

**Return response (200):**
```json
{
  "rentalId": 501,
  "endStationId": 5,
  "endTime": "2026-12-05T15:40:00",
  "durationMinutes": 70,
  "totalFee": 4.67,
  "payment": {
    "id": 301,
    "status": "PAID",
    "method": "SIMULATED",
    "amount": 4.67
  }
}
```

> The `4.67` amount is calculated from the rental's captured pricing snapshot using the confirmed proportional rule.

### 10.5 Maintenance

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/api/maintenance/bicycles` | MAINTENANCE_STAFF or ADMIN | List bicycles for problem reporting |
| POST | `/api/maintenance/reports` | MAINTENANCE_STAFF or ADMIN | Report a bicycle problem |
| GET | `/api/maintenance/tasks/me` | MAINTENANCE_STAFF | Assigned open/in-progress tasks |
| PUT | `/api/maintenance/tasks/{id}/status` | Assigned staff or ADMIN | Update task status |
| GET | `/api/maintenance/tasks/me/history` | MAINTENANCE_STAFF | Own resolved tasks |
| GET | `/api/admin/maintenance/tasks?status=&staffId=` | ADMIN | All maintenance tasks |
| POST | `/api/admin/maintenance/tasks` | ADMIN | Create/assign a task |
| PUT | `/api/admin/maintenance/tasks/{id}` | ADMIN | Edit/assign a task |

### 10.6 Users and dashboard

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/api/admin/users?role=&status=` | ADMIN | List users |
| POST | `/api/admin/users/maintenance-staff` | ADMIN | Create maintenance-staff account |
| PATCH | `/api/admin/users/{id}/status` | ADMIN | Activate/disable user |
| GET | `/api/admin/dashboard/summary` | ADMIN | Dashboard counts |

### 10.7 Pricing management (ADMIN only)

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/api/admin/pricing/current` | ADMIN | View the active pricing configuration |
| GET | `/api/admin/pricing/history?page=&size=` | ADMIN | View pricing change history |
| POST | `/api/admin/pricing` | ADMIN | Create and activate a new pricing configuration |

**Create pricing request:**
```json
{
  "basePrice": 2.00,
  "baseDurationSeconds": 1800,
  "minimumCharge": 2.00,
  "minimumChargeEnabled": true,
  "currency": "CNY",
  "roundingMode": "HALF_UP"
}
```

**Current pricing response:**
```json
{
  "id": 4,
  "basePrice": 2.00,
  "baseDurationSeconds": 1800,
  "minimumCharge": 2.00,
  "minimumChargeEnabled": true,
  "currency": "CNY",
  "currencyLabel": "RMB",
  "roundingMode": "HALF_UP",
  "active": true,
  "effectiveFrom": "2026-12-05T20:00:00",
  "effectiveTo": null,
  "createdBy": {
    "id": 1,
    "username": "admin",
    "fullName": "System Administrator"
  },
  "createdAt": "2026-12-05T20:00:00"
}
```

**Pricing history response:**
```json
{
  "items": [
    {
      "id": 4,
      "basePrice": 2.00,
      "baseDurationSeconds": 1800,
      "minimumCharge": 2.00,
      "minimumChargeEnabled": true,
      "currency": "CNY",
      "currencyLabel": "RMB",
      "roundingMode": "HALF_UP",
      "active": true,
      "effectiveFrom": "2026-12-05T20:00:00",
      "effectiveTo": null,
      "createdBy": { "id": 1, "username": "admin", "fullName": "System Administrator" },
      "createdAt": "2026-12-05T20:00:00"
    },
    {
      "id": 3,
      "basePrice": 2.00,
      "baseDurationSeconds": 1800,
      "minimumCharge": 2.00,
      "minimumChargeEnabled": true,
      "currency": "CNY",
      "currencyLabel": "RMB",
      "roundingMode": "HALF_UP",
      "active": false,
      "effectiveFrom": "2026-12-01T09:00:00",
      "effectiveTo": "2026-12-05T20:00:00",
      "createdBy": { "id": 1, "username": "admin", "fullName": "System Administrator" },
      "createdAt": "2026-12-01T09:00:00"
    }
  ],
  "page": 0,
  "size": 20,
  "totalItems": 2
}
```

**Rules:**
- Only `ADMIN` may access these endpoints.
- The server sets `effectiveFrom`, `active`, `createdBy`, and `createdAt`; clients must not supply them.
- A successful activation returns HTTP 201.
- Invalid values return HTTP 400 with field errors.
- `currency` is stored as `CNY`; responses include `currencyLabel: "RMB"` for display. `currencyLabel` is derived and is not stored.
- There is no `PUT` or `DELETE` endpoint for pricing history. History is read-only.
- The only write path for an existing configuration is activation, which may set `active` from `true` to `false` and set `effective_to` once. Amounts, creator, `createdAt`, and `effectiveFrom` are immutable.
- `POST /api/admin/pricing` always inserts a new configuration; it never updates an existing configuration's amounts.

### 10.8 Error response format

```json
{
  "timestamp": "2026-12-05T14:30:00",
  "status": 400,
  "error": "Bad Request",
  "message": "Validation failed",
  "path": "/api/auth/register",
  "fieldErrors": [
    { "field": "email", "message": "must be a well-formed email address" }
  ]
}
```

---

## 11. Security design

- Passwords hashed with BCrypt.
- JWT signed with a secret supplied through the `JWT_SECRET` environment variable; never committed.
- JWT contains user ID, username, and role; expiration is configurable (default 60 minutes).
- Stateless sessions; CSRF disabled for the JSON API.
- Public endpoints: `/api/health`, `/api/auth/register`, `/api/auth/login`, `/v3/api-docs/**`, `/swagger-ui/**`, `/swagger-ui.html`.
- All other endpoints require a valid JWT.
- Role rules:
  - `/api/admin/**` → `ADMIN`
  - `/api/maintenance/**` → `MAINTENANCE_STAFF` or `ADMIN`
  - customer rental/payment endpoints → `CUSTOMER`, with ownership checks
- Pricing endpoints under `/api/admin/pricing/**` are `ADMIN`-only. Every activation records the authenticated administrator's ID and timestamp.
- Administrator account initialization: a seed mechanism in Phase 3 using environment variables or a one-time command; no public admin registration.
- The frontend will be served by Spring Boot static resources, so same-origin requests are expected; CORS is not required initially.
- Never log passwords, JWT values, or database credentials.

---

## 12. Planned package structure

```
com.ebrms
├── config        # Security, OpenAPI, JPA auditing
├── security      # JWT filter, token service, user details
├── common        # exceptions, error response, base entity
├── user          # entity, repository, service, controller, DTOs
├── station       # entity, repository, service, controller, DTOs
├── bicycle       # entity, repository, service, controller, DTOs
├── rental        # entity, repository, service, controller, DTOs
├── payment       # entity, repository, service, controller, DTOs
└── maintenance   # entity, repository, service, controller, DTOs
```

Controllers handle HTTP and validation; services hold business rules and transactions; repositories handle persistence. DTOs are used at the API boundary; entities are not returned directly.

---

## 13. Assumptions and open decisions

### Confirmed

- Spring Boot 3.5.16, Java 21, Maven, MySQL 8.4 LTS, `ebike_rental`.
- Three roles: `CUSTOMER`, `ADMIN`, `MAINTENANCE_STAFF`.
- Simulated QR unlocking and payment.
- Return to any active station.
- Pessimistic row locks for rental start and pricing activation.
- Pricing rule: Option A — proportional per-minute with a 2.00 RMB minimum, HALF_UP to two decimals.
- Initial defaults: 2.00 RMB per 1800 seconds, minimum 2.00 RMB, minimum enabled.
- Currency is stored as `CNY` (ISO 4217) and displayed as `RMB`.
- Administrators can change pricing; customers and maintenance staff cannot.

### Awaiting student confirmation

1. **UML diagrams:** the student must review and verify the diagrams in `06_UML_DIAGRAMS.md`.

### Design decisions chosen for this draft (confirm if you disagree)

- Pricing activation is immediate; future-dated scheduling is not included in the prototype.
- The minimum charge may be disabled; when disabled, no minimum is applied but the stored amount remains in history.
- Only `HALF_UP` rounding is supported.
- Only one pricing configuration may be active at a time.

### Assumptions (change if the student disagrees)

- A customer may have more than one active rental only if the UI allows it; no one-active-rental rule is enforced unless requested.
- Bicycles and users with history are deactivated, not physically deleted.
- Payment is created only when a rental is returned.
- Maintenance tasks can be reported by maintenance staff or administrators; customers do not report problems in this prototype.
- The frontend is served from Spring Boot static resources.
