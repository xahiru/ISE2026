# Hospital E-R Diagram

```mermaid
erDiagram
    PATIENT }o--o{ DOCTOR : "is treated by"
    PATIENT ||--o{ TEST_LOG : "has"
    DOCTOR  ||--o{ TEST_LOG : "conducts"
    TEST    ||--o{ TEST_LOG : "is type of"

    PATIENT {
        int patient_id PK
        string name
        date birth_date
        string phone
        string address
    }
    DOCTOR {
        int doctor_id PK
        string name
        string specialty
        string phone
    }
    TEST {
        int test_id PK
        string test_name
        string description
    }
    TEST_LOG {
        int log_id PK
        int patient_id FK
        int test_id FK
        int doctor_id FK
        date test_date
        string result
    }
```

The SQL code is in `hospital.sql`.
