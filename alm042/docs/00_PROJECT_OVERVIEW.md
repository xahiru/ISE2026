# Electric Bicycle Rental Management System (EBRMS)

## Project identity
- **Project title:** Electric Bicycle Rental Management System (EBRMS)
- **Chinese title:** 共享电动自行车租赁管理系统
- **Course context:** Software Engineering university final project
- **Platform:** Web application
- **Repository branch:** `alm042`
- **Student Fork (`origin`):** `https://github.com/Abudy512/ISE2026.git`
- **Teacher repository (`upstream`):** `https://github.com/xahiru/ISE2026.git`

## Workspace and repository layout

- **Git repository root:** `D:\projects\alm042\ISE2026`
- **Student project workspace:** `D:\projects\alm042\ISE2026\alm042`
- **Working branch:** `alm042`

All files that belong to this project — documentation, backend and frontend source code, database scripts, tests, reports, README, and project-specific configuration — must live inside `alm042`. Do not create project files in the repository root. Do not touch files that belong to other students.

When running Git commands, stage explicit paths under `alm042/` (for example `git add alm042/README.md`). Never use `git add .`, and never stage the repository root or another student's folder.

No separate environment report is required; verification results are recorded in the Phase 0 checklist.

## Product roles
1. **Customer:** register, sign in, find available bicycles, start and end rentals, view rental and payment history, manage profile.
2. **Administrator:** manage users, bicycles, stations, rentals, payments, maintenance, and dashboard information.
3. **Maintenance Staff:** view assigned maintenance tasks, report bicycle problems, update task status, view maintenance history, manage profile.

Customers self-register. Public administrator registration must not exist. Administrator accounts are initialized securely; administrators create maintenance-staff accounts. A shared login redirects users according to role.

## Agreed technical direction
- Frontend: HTML5, CSS3, vanilla JavaScript.
- Backend: Java 21, Spring Boot 3.5.x, Maven, Spring Web, Spring Data JPA, Spring Security, JWT authentication, Bean Validation.
- API style: REST APIs returning JSON.
- API documentation: Swagger / OpenAPI.
- Database: MySQL 8.4 LTS, database name `ebike_rental`, JDBC URL `jdbc:mysql://127.0.0.1:3306/ebike_rental`.
- Version control: Git + GitHub, branch `alm042`.
- UI direction: green and white design, dashboard layout with a left sidebar and top navigation.

## Product rules
- Multiple bicycle stations are supported.
- A customer may return a bicycle to any registered station.
- Bicycle states: `Available`, `Rented`, `Maintenance`, `Unavailable`.
- A rental may start only for an available bicycle.
- The backend must prevent two customers from renting the same bicycle concurrently.
- A return records the return station, calculates the rental fee, and creates a payment record.
- Confirmed default price: 2 RMB per 30 minutes, proportional, HALF_UP to two decimals, with a 2 RMB minimum charge (for example, 90 minutes = 6 RMB).
- Rental pricing is administrator-configurable. Each rental captures the pricing configuration active when it started, so later pricing changes do not alter its fee.
- Pricing history is preserved; previous configurations are never overwritten or deleted.
- QR unlocking and payment are simulated in the prototype.

## Explicitly out of scope unless the student later approves
- Real payment gateway integration (Alipay / WeChat Pay).
- Real GPS tracking, IoT hardware, physical QR locks, or external hardware services.
- Native Android/iOS applications.
- Docker.
- React, Vue, Angular, or other frontend frameworks.
- MongoDB, Redis, or Python for this project.
- Installing Node.js project dependencies or creating a Node.js application. Node.js may exist only as part of an unrelated tool runtime.

## UI page scope
### Customer
- Dashboard / Home
- Find Bicycle
- My Rentals
- Payment History
- Profile
- Logout

### Administrator
- Dashboard
- Users
- Bicycles
- Stations
- Rentals
- Payments
- Pricing
- Maintenance
- Optional Reports / Settings
- Logout

### Maintenance Staff
- Dashboard
- Maintenance Tasks
- Report Problem
- Maintenance History
- Profile
- Logout

## University submission requirements

These are the requirements stated in the student's assignment brief. The original `Final Project.docx` file is not present in this workspace; do not invent additional mandatory deliverables.

- Final report of at least 1,200 words.
- At least 10 presentation slides for a 10–15 minute presentation, followed by 2–3 minutes of Q&A.
- Stakeholder identification.
- Project scope and objectives.
- Functional and non-functional requirements.
- At least three detailed use cases.
- User stories with acceptance criteria.
- At least two activity diagrams.
- At least two sequence diagrams.
- Work Breakdown Structure (WBS).
- Gantt chart.
- Risk management plan.
- Working software prototype.
- Test cases.
- Complete source code submitted as a ZIP or GitHub link.

The student must personally understand and verify all UML diagrams and presentation claims. Do not present AI-generated diagrams as independently designed or verified student work.

## Project quality expectations
- Keep the implementation understandable and demonstrable by a third-year Software Engineering student.
- Prefer a working, testable core prototype over unnecessary complexity.
- Explain technical decisions in plain language and keep documentation synchronized with the implementation.
- Do not claim a feature works unless it has been tested and evidence is recorded.
