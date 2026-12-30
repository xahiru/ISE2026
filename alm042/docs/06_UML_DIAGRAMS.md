# EBRMS — UML and Design Diagrams

**Phase:** 2 — Requirements and system design
**Status:** Draft for student review. These diagrams are AI-assisted and must be understood, verified, and completed by the student before being presented as coursework.

> **Important:** Do not submit these diagrams as independently designed or verified student work. Review every actor, relationship, flow, and message, then correct anything that does not match your understanding.

The diagrams use Mermaid syntax and render in Markdown viewers that support Mermaid (for example, VS Code with a Mermaid extension, GitHub, or IntelliJ Markdown preview).

---

## 1. Use case overview

```mermaid
flowchart LR
    Customer(["Customer"])
    Admin(["Administrator"])
    Staff(["Maintenance Staff"])

    UC01(("Register / Login"))
    UC02(("View available bicycles"))
    UC03(("Start rental"))
    UC04(("Return bicycle"))
    UC05(("View rental / payment history"))
    UC06(("Manage users"))
    UC07(("Create maintenance staff"))
    UC08(("Manage bicycles / stations"))
    UC09(("View dashboard / reports"))
    UC10(("View assigned maintenance tasks"))
    UC11(("Report bicycle problem"))
    UC12(("Update maintenance task status"))
    UC13(("Manage rental pricing"))

    Customer --> UC01
    Customer --> UC02
    Customer --> UC03
    Customer --> UC04
    Customer --> UC05

    Admin --> UC01
    Admin --> UC06
    Admin --> UC07
    Admin --> UC08
    Admin --> UC09
    Admin --> UC12
    Admin --> UC13

    Staff --> UC01
    Staff --> UC10
    Staff --> UC11
    Staff --> UC12
```

---

## 2. System architecture overview

```mermaid
flowchart LR
    Browser["HTML5 / CSS3 / Vanilla JavaScript Frontend"]
    API["Spring Boot REST API"]
    Security["Spring Security + JWT"]
    Services["Service Layer"]
    Repos["Spring Data JPA Repositories"]
    DB[("MySQL 8.4")]
    Swagger["Swagger / OpenAPI"]

    Browser -->|"JSON over HTTP"| API
    API --> Security
    Security --> Services
    Services --> Repos
    Repos --> DB
    API --> Swagger
```

---

## 3. Entity-relationship diagram

```mermaid
erDiagram
    USERS ||--o{ RENTALS : "makes"
    USERS ||--o{ MAINTENANCE_TASKS : "assigned to"
    USERS ||--o{ MAINTENANCE_TASKS : "reports"
    STATIONS ||--o{ BICYCLES : "hosts"
    STATIONS ||--o{ RENTALS : "start station"
    STATIONS ||--o{ RENTALS : "end station"
    BICYCLES ||--o{ RENTALS : "rented in"
    BICYCLES ||--o{ MAINTENANCE_TASKS : "has"
    RENTALS ||--o| PAYMENTS : "generates"
    USERS ||--o{ PRICING_CONFIGS : "creates"
    PRICING_CONFIGS ||--o{ RENTALS : "applied to"

    USERS {
        bigint id PK
        varchar username UK
        varchar email UK
        varchar password_hash
        varchar full_name
        varchar phone
        varchar role
        varchar status
        datetime created_at
        datetime updated_at
    }

    STATIONS {
        bigint id PK
        varchar name UK
        varchar address
        int capacity
        varchar status
        datetime created_at
        datetime updated_at
    }

    BICYCLES {
        bigint id PK
        varchar code UK
        varchar model
        bigint station_id FK
        varchar status
        datetime created_at
        datetime updated_at
    }

    RENTALS {
        bigint id PK
        bigint customer_id FK
        bigint bicycle_id FK
        bigint start_station_id FK
        bigint end_station_id FK
        datetime start_time
        datetime end_time
        int duration_minutes
        varchar status
        decimal total_fee
        bigint pricing_config_id FK
        decimal pricing_base_price
        int pricing_base_duration_seconds
        decimal pricing_minimum_charge
        boolean pricing_minimum_charge_enabled
        varchar pricing_currency
        varchar pricing_rounding_mode
        datetime pricing_effective_from
        datetime created_at
        datetime updated_at
    }

    PAYMENTS {
        bigint id PK
        bigint rental_id FK
        bigint customer_id FK
        decimal amount
        varchar method
        varchar status
        datetime paid_at
        datetime created_at
    }

    MAINTENANCE_TASKS {
        bigint id PK
        bigint bicycle_id FK
        bigint assigned_staff_id FK
        bigint reported_by_id FK
        text description
        varchar priority
        varchar status
        text resolution_notes
        datetime created_at
        datetime updated_at
        datetime resolved_at
    }

    PRICING_CONFIGS {
        bigint id PK
        decimal base_price
        int base_duration_seconds
        decimal minimum_charge
        boolean minimum_charge_enabled
        varchar currency
        varchar rounding_mode
        boolean active
        datetime effective_from
        datetime effective_to
        bigint created_by FK
        datetime created_at
    }
```

**Currency:** `PRICING_CONFIGS.currency` and `RENTALS.pricing_currency` store the ISO code `CNY`; the UI displays `RMB`.

**Single active configuration:** `PRICING_CONFIGS.active_marker` is a generated uniqueness column (1 when active, NULL otherwise) with a unique index. It is omitted from the conceptual ER because it is a database enforcement detail, not a business field.

---

## 4. Activity diagram — customer starts a rental

```mermaid
flowchart TD
    A([Start]) --> B[Customer selects an available bicycle]
    B --> C[Frontend sends POST /api/rentals]
    C --> D{JWT valid and role CUSTOMER?}
    D -- No --> E[Return 401 or 403]
    D -- Yes --> F[Begin transaction]
    F --> F1[Read active pricing config with shared lock and capture snapshot]
    F1 --> G[Lock bicycle row FOR UPDATE]
    G --> H{Bicycle status AVAILABLE?}
    H -- No --> I[Rollback and return 409]
    H -- Yes --> J[Set bicycle status RENTED]
    J --> K[Create rental ACTIVE with pricing snapshot]
    K --> L[Commit transaction]
    L --> M[Return 201 with rental details]
    M --> N([End])
```

---

## 5. Activity diagram — customer returns a bicycle and pays

```mermaid
flowchart TD
    A([Start]) --> B[Customer selects a return station]
    B --> C[Frontend sends POST /api/rentals/id/return]
    C --> D{Rental ACTIVE and owned by customer?}
    D -- No --> E[Return 404, 403, or 409]
    D -- Yes --> F[Begin transaction]
    F --> G[Lock rental, bicycle, and station rows]
    G --> H[Set end time and end station]
    H --> I[Calculate duration and fee from rental pricing snapshot]
    I --> J[Set rental COMPLETED and total fee]
    J --> K[Set bicycle AVAILABLE at return station]
    K --> L[Create PAID simulated payment]
    L --> M[Commit transaction]
    M --> N[Return rental, fee, and payment]
    N --> O([End])
```

---

## 6. Sequence diagram — start rental

```mermaid
sequenceDiagram
    actor Customer
    participant UI as Frontend
    participant API as RentalController
    participant Security as JWT Security Filter
    participant Service as RentalService
    participant PricingRepo as PricingConfigRepository
    participant Repo as BicycleRepository
    participant DB as MySQL

    Customer->>UI: Select bicycle
    UI->>API: POST /api/rentals {bicycleId}
    API->>Security: Validate JWT and CUSTOMER role
    Security-->>API: Authorized
    API->>Service: startRental(customerId, bicycleId)
    Service->>DB: BEGIN
    Service->>PricingRepo: findActiveForShare()
    PricingRepo->>DB: SELECT ... FOR SHARE
    DB-->>PricingRepo: Active pricing configuration
    Service->>Service: capture pricing snapshot
    Service->>Repo: findByIdForUpdate(bicycleId)
    Repo->>DB: SELECT ... FOR UPDATE
    DB-->>Repo: Bicycle row
    alt Bicycle is AVAILABLE
        Service->>Repo: save(status = RENTED)
        Service->>DB: INSERT rental (ACTIVE + pricing snapshot)
        Service->>DB: COMMIT
        Service-->>API: RentalResponse
        API-->>UI: 201 Created
    else Bicycle is not AVAILABLE
        Service->>DB: ROLLBACK
        Service-->>API: ConflictException
        API-->>UI: 409 Conflict
    end
```

---

## 7. Sequence diagram — return bicycle and payment

```mermaid
sequenceDiagram
    actor Customer
    participant UI as Frontend
    participant API as RentalController
    participant Service as RentalService
    participant Payment as PaymentService
    participant DB as MySQL

    Customer->>UI: Choose return station
    UI->>API: POST /api/rentals/{id}/return {returnStationId}
    API->>Service: returnBicycle(customerId, rentalId, stationId)
    Service->>DB: BEGIN
    Service->>DB: Load rental, bicycle, and station FOR UPDATE
    alt Rental is ACTIVE and owned by customer
        Service->>Service: endTime = now
        Service->>Service: fee = calculateFee(startTime, endTime, rental.pricingSnapshot)
        Service->>DB: UPDATE rental (COMPLETED, end station, fee)
        Service->>DB: UPDATE bicycle (AVAILABLE, return station)
        Service->>Payment: createPaidPayment(rental, fee)
        Payment->>DB: INSERT payment (PAID)
        Service->>DB: COMMIT
        Service-->>API: ReturnResponse
        API-->>UI: 200 OK
    else Rental is invalid
        Service->>DB: ROLLBACK
        Service-->>API: NotFoundException or ConflictException
        API-->>UI: 404 or 409
    end
```

---

## 8. Sequence diagram — administrator updates pricing

```mermaid
sequenceDiagram
    actor Admin
    participant UI as Admin Dashboard
    participant API as PricingController
    participant Service as PricingService
    participant Repo as PricingConfigRepository
    participant DB as MySQL

    Admin->>UI: Edit pricing and save
    UI->>API: POST /api/admin/pricing
    API->>Service: activate(newConfiguration, adminId)
    Service->>DB: BEGIN
    Service->>Repo: findActiveForUpdate()
    Repo->>DB: SELECT ... FOR UPDATE
    DB-->>Repo: Current active configuration
    Service->>DB: UPDATE old config (active = false, effective_to = now)
    Service->>DB: INSERT new config (active = true, effective_from = now, created_by = adminId)
    Service->>DB: COMMIT
    Service-->>API: PricingConfigResponse
    API-->>UI: 201 Created
    UI-->>Admin: Show active configuration and effective time
```

The activation is one transaction: a rollback restores the old active row. The unique `active_marker` constraint prevents two active rows even if application logic is incorrect.

---

## 9. Student verification checklist

Before accepting these diagrams, confirm:

- [ ] The actors are exactly Customer, Administrator, and Maintenance Staff.
- [ ] The use case links match the permissions table in `05_REQUIREMENTS_AND_DESIGN.md`.
- [ ] The ER diagram matches the entity design and cardinals.
- [ ] The rental-start flow explains how concurrent rentals are prevented.
- [ ] The rental-start flow shows the pricing snapshot being captured.
- [ ] The return flow records the return station, uses the rental's pricing snapshot, calculates the fee, and creates a payment.
- [ ] The pricing-update sequence shows the old configuration being superseded and a new one activated.
- [ ] The pricing-update sequence shows that only `active` and `effective_to` change on the old row.
- [ ] The single-active guarantee is understood: generated `active_marker` column plus a unique index.
- [ ] The ER diagram shows `PRICING_CONFIGS`, the rental pricing snapshot fields, and the relationships.
- [ ] Currency is stored as `CNY` and displayed as `RMB`.
- [ ] The sequence diagrams match the planned REST endpoints.
- [ ] Any diagram you cannot explain has been corrected or removed.
