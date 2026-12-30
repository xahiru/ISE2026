# Stakeholders and Requirements Elicitation

## 1. Stakeholders and System Users

| Stakeholder | Type | Description | Main Interest |
|---|---|---|---|
| Patient | Primary user | Person receiving care | Easy booking, access to own records and bills |
| Doctor | Primary user | Diagnoses and treats patients | Quick access to history, easy prescription entry |
| Receptionist | Primary user | Registers patients, manages appointments | Fast registration, no double-booking |
| Administrator | Primary user | Manages users, roles and system settings | Control, security, reports |
| Hospital Management | Secondary | Owns and funds the system | Efficiency, lower costs |
| Billing staff | Secondary | Handles payments and invoices | Accurate bills |

## 2. Elicitation Techniques Used

| Technique | How it was used | What it revealed |
|---|---|---|
| Personal experience | Recalled my own / family hospital visits | Long queues, repeated form filling, unclear bills |
| Document analysis | Studied typical registration forms, prescriptions and invoices | Required data fields for each module |
| Analysis of similar systems | Reviewed existing hospital management systems | Common features; which ones to defer |
| Brainstorming | Listed needed features for each role | Initial requirement list |
| Mini questionnaire (only if you do it) | Asked [n] people about their last hospital visit | Waiting time and booking were the main concerns |

## 3. Analysis of Gathered Requirements

- **Cleaning:** duplicate or similar needs were merged (e.g. "lost files" and "slow record search" became one requirement: fast patient record retrieval).
- **Grouping:** requirements were grouped by module: registration, appointments, medical records, prescriptions, billing, and administration/security.
- **Conflict resolved:** receptionists want fast registration, while the hospital wants complete patient data. Resolution: only the essential fields are required to register, and the rest can be added later.
- **Classification:** each item was labelled functional (what the system does) or non-functional (how well it does it).

## 4. Prioritisation (MoSCoW)

- **Must:** login with roles, patient registration, appointment booking, medical records, prescriptions, billing
- **Should:** search and filter, appointment cancellation and rescheduling, audit log
- **Could:** printable bills, simple admin report
- **Won't (this version):** real payment, insurance, telemedicine, mobile app

## 5. Non-Functional Requirements (preview)

| Category | Requirement |
|---|---|
| Security | Passwords hashed; each role sees only its own screens |
| Performance | Patient search returns in under 2 seconds |
| Usability | A receptionist can register a patient in under 2 minutes |
| Reliability | Data saved to the database after every action |