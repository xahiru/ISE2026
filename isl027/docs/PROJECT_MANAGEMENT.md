# Software Project Management

**Project:** LabReserve Academic - University Laboratory Equipment Reservation and Maintenance Management System

**Project Type:** Software Engineering Final Project

## 1. Project Overview

LabReserve Academic is a university laboratory equipment reservation and maintenance management system. The project focuses on developing a functional, maintainable and well-documented software prototype that supports equipment borrowing, administrative supervision and maintenance activities.

Project management activities are intended to keep development within the defined scope, organize technical work, manage risks and ensure that the final deliverables satisfy the course requirements.

## 2. Project Scope and Objectives

The project covers the design, implementation, testing and documentation of a local web-based laboratory management system.

The project management objectives are to:

- Complete the essential system functions within the academic submission period.
- Maintain consistency between requirements, system models and implementation.
- Organize development into manageable and verifiable tasks.
- Keep the application compact and maintainable.
- Identify technical risks before final submission.
- Prepare complete and accurate academic deliverables.

External institutional integration, cloud deployment, hardware tracking and production-scale infrastructure are excluded from the current scope.

Detailed functional boundaries are defined in REQUIREMENTS.md.

## 3. Project Deliverables

| ID | Deliverable | Acceptance Criteria |
| --- | --- | --- |
| D-01 | Requirements documentation | Defined scope, stakeholders, functional requirements, quality requirements and priorities |
| D-02 | System design | Consistent use case, activity, sequence and class diagrams |
| D-03 | Database design | Relational schema and entity relationships matching the application |
| D-04 | Application source code | Working core functions and role-based access control |
| D-05 | Database configuration | MySQL schema initialization and setup instructions |
| D-06 | Verification documentation | Test cases, expected results and recorded verification evidence |
| D-07 | Project documentation | README, project management, use cases and supporting documents |
| D-08 | Final report | Complete academic report addressing the assessment criteria |
| D-09 | Presentation | Slides explaining the problem, design, implementation and results |
| D-10 | Final repository | Organized source code and documentation without private configuration files |

## 4. Development Methodology

The project follows an iterative and incremental development approach.

The system was developed through manageable functional increments rather than treating the complete application as a single implementation task.

Each increment follows a general development cycle:

1. Identify or refine the requirement.
2. Review the relevant system design.
3. Implement the required functionality.
4. Verify the implementation.
5. Correct identified issues.
6. Review the effect on existing functionality.

This approach supports continuous improvement without requiring unnecessary changes to completed modules.

For example, reservation details, checkout eligibility messages and administrator role management were refined after reviewing the working prototype.

The project is an individual development effort and does not claim to follow a formal team-based Scrum process.

## 5. Work Breakdown Structure

The Work Breakdown Structure (WBS) divides the project into smaller work packages.

### 1. Project Initiation and Requirements

- 1.1 Define the project problem and objectives.
- 1.2 Identify stakeholders and system actors.
- 1.3 Determine functional and non-functional requirements.
- 1.4 Define project scope and priorities.

### 2. System Analysis and Design

- 2.1 Design the use case model.
- 2.2 Design activity diagrams.
- 2.3 Design sequence diagrams.
- 2.4 Design the class structure.
- 2.5 Design the relational database.
- 2.6 Review role permissions and business rules.

### 3. Application Development

- 3.1 Configure the Python and MySQL environment.
- 3.2 Implement authentication and account management.
- 3.3 Implement equipment catalogue and management.
- 3.4 Implement reservation scheduling and conflict prevention.
- 3.5 Implement reservation approval and rejection.
- 3.6 Implement checkout and return.
- 3.7 Implement maintenance management.
- 3.8 Implement notifications and reservation history.
- 3.9 Develop the user interface and theme options.

### 4. System Verification

- 4.1 Verify Python syntax and application initialization.
- 4.2 Test authentication and role permissions.
- 4.3 Test reservation and circulation workflows.
- 4.4 Test maintenance and notification behaviour.
- 4.5 Verify database connectivity and schema.
- 4.6 Perform regression testing and correct identified issues.
- 4.7 Review the final application source code.

### 5. Documentation and Design Finalization

- 5.1 Prepare the README and configuration guide.
- 5.2 Finalize requirements documentation.
- 5.3 Prepare project management documentation.
- 5.4 Document use cases and user stories.
- 5.5 Prepare software test cases.
- 5.6 Establish requirements traceability.
- 5.7 Review UML diagrams against the implementation.
- 5.8 Finalize the entity-relationship diagram.

### 6. Academic Submission

- 6.1 Prepare the final report.
- 6.2 Prepare presentation slides.
- 6.3 Rehearse the system demonstration.
- 6.4 Review repository contents.
- 6.5 Submit the required deliverables.

## 6. Project Schedule

The following schedule represents an estimated planning baseline using relative working days.

It is not a historical timesheet. Task durations are planning estimates, and actual development may involve overlapping activities or repeated revisions.

### 6.1 Activities and Dependencies

| Task | Activity | Estimated Duration | Planned Days | Predecessor |
| --- | --- | --- | --- | --- |
| T-01 | Project initiation and requirements analysis | 1 day | D1 | None |
| T-02 | Initial system and database design | 1 day | D2 | T-01 |
| T-03 | Environment setup, authentication and equipment management | 1 day | D3 | T-02 |
| T-04 | Reservation, approval, checkout and return | 2 days | D4-D5 | T-03 |
| T-05 | Maintenance, notifications and administrative functions | 1 day | D6 | T-04 |
| T-06 | User interface refinement and theme customization | 1 day | D7 | T-05 |
| T-07 | Functional verification and regression testing | 1 day | D8 | T-06 |
| T-08 | Documentation and final system modelling | 2 days | D9-D10 | T-07 |
| T-09 | Final report and presentation preparation | 2 days | D11-D12 | T-08 |
| T-10 | Final review and submission | 1 day | D13 | T-09 |

The estimated baseline contains 13 working days. Dependencies identify the main completion order rather than preventing earlier preparation or iterative review.

### 6.2 Gantt Chart

Legend: X = planned working day.

| Activity | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | D9 | D10 | D11 | D12 | D13 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| T-01 Requirements | X | | | | | | | | | | | | |
| T-02 Initial design | | X | | | | | | | | | | | |
| T-03 Foundation | | | X | | | | | | | | | | |
| T-04 Reservation and circulation | | | | X | X | | | | | | | | |
| T-05 Management functions | | | | | | X | | | | | | | |
| T-06 Interface refinement | | | | | | | X | | | | | | |
| T-07 Verification | | | | | | | | X | | | | | |
| T-08 Documentation and modelling | | | | | | | | | X | X | | | |
| T-09 Report and presentation | | | | | | | | | | | X | X | |
| T-10 Review and submission | | | | | | | | | | | | | X |

The schedule may be adjusted according to technical findings and the official academic submission deadline.

## 7. Project Milestones

| Milestone | Description | Planned Completion | Completion Criteria |
| --- | --- | --- | --- |
| M-01 | Initial requirements established | D1 | Project scope and core requirements identified |
| M-02 | Initial design established | D2 | Core system and database structure defined |
| M-03 | Core implementation completed | D6 | Main application workflows operational |
| M-04 | Interface completed | D7 | Role-specific pages and theme options available |
| M-05 | Application verification completed | D8 | Planned regression checks and database inspection completed |
| M-06 | Documentation and modelling completed | D10 | Required documents and diagrams reviewed |
| M-07 | Academic deliverables prepared | D12 | Final report and presentation ready |
| M-08 | Project submitted | D13 | Required files reviewed and submitted |

Milestones provide measurable completion points and help identify work that remains unfinished.

## 8. Resource Planning

### 8.1 Human Resources

The project is developed by one student, who is responsible for the following activities:

| Responsibility | Assigned Resource |
| --- | --- |
| Requirements analysis | Student developer |
| Project planning | Student developer |
| Software and database design | Student developer |
| Application implementation | Student developer |
| Software verification | Student developer |
| Documentation | Student developer |
| Final presentation | Student developer |

The course instructor provides academic requirements and evaluates the final deliverables. The instructor is not treated as a member of the implementation team.

### 8.2 Hardware Resources

| Resource | Purpose |
| --- | --- |
| Personal Windows laptop | Software development and local testing |
| Local storage | Source code, diagrams, documentation and backups |
| Network connection | Dependency installation and repository synchronization |

The application does not require a dedicated production server or specialized computing hardware.

### 8.3 Software Resources

| Resource | Purpose |
| --- | --- |
| Python 3.11 | Application development |
| Flask | Web application framework |
| MySQL 8 | Persistent relational database |
| Flask-SQLAlchemy | Database models and data access |
| Flask-Login | Authentication and session management |
| Flask-WTF | Form protection |
| Visual Studio Code | Source code editing |
| MySQL Workbench | Database inspection and management |
| Draw.io | Software and database modelling |
| Git and GitHub | Version control and submission |
| Web browser | Application testing and demonstration |

### 8.4 Cost and Time Constraints

The project uses existing personal hardware, local development infrastructure and available software tools.

No paid cloud infrastructure is required. The development scope is limited to functions that can be implemented, verified and explained within the academic project period.

## 9. Risk Management

Risks are evaluated using qualitative probability and impact ratings.

Probability and impact are classified as Low, Medium or High. The ratings represent planning judgments rather than measured statistical probabilities.

| ID | Risk | Probability | Impact | Mitigation |
| --- | --- | --- | --- | --- |
| R-01 | Conflicting equipment reservations | Medium | High | Validate reservation intervals and use equipment-level database locking. |
| R-02 | Unauthorized access to restricted functions | Medium | High | Enforce server-side role checks and perform access-control tests. |
| R-03 | Database connection or configuration failure | Medium | High | Maintain environment configuration instructions and verify MySQL connectivity. |
| R-04 | Regression after application changes | Medium | High | Apply small changes and rerun relevant regression checks. |
| R-05 | Accidental source code or database loss | Low | High | Maintain backups and use version control. |
| R-06 | Inconsistent requirements, diagrams and implementation | Medium | High | Review system models and maintain requirements traceability. |
| R-07 | Administrator account lockout | Low | High | Protect an administrator from removing or deactivating their own access. |
| R-08 | Incomplete documentation before submission | Medium | High | Divide documentation into separate work packages and review milestones. |
| R-09 | Exposure of private database configuration | Low | High | Exclude private environment files from version control and inspect staged files. |
| R-10 | Uncontrolled growth of application complexity | Medium | Medium | Maintain the defined scope and review module responsibilities. |
| R-11 | Unexpected behaviour in concurrent MySQL transactions | Medium | High | Use transaction controls and perform dedicated concurrent-operation tests where feasible. |
| R-12 | Demonstration failure | Medium | High | Verify the local environment and rehearse the main demonstration workflow. |

The student developer is responsible for monitoring and managing these risks.

### 9.1 Risk Monitoring

Risk monitoring focuses on:

- Failed tests or unexpected application behaviour.
- Database connectivity and configuration problems.
- Requirements or diagrams that no longer match the implementation.
- Changes that introduce unnecessary complexity.
- Remaining work relative to the submission deadline.

When a significant issue is identified, the affected requirement, implementation and verification evidence should be reviewed together.

## 10. Quality Management

Quality management focuses on correctness, consistency, maintainability and suitability for academic demonstration.

| Quality Area | Control Method |
| --- | --- |
| Functional correctness | Functional and regression testing |
| Access control | Role permission and session protection tests |
| Data integrity | Reservation validation and database transaction checks |
| Usability | Manual review of navigation, forms and status information |
| Maintainability | Modular source code, shared helpers and source review |
| Documentation quality | Review against requirements and implementation |
| Configuration safety | Environment and Git repository inspection |
| Database compatibility | Local MySQL connectivity and schema verification |

### 10.1 Verification Baseline

The local verification performed on 10 December 2026 recorded:

- 99 reported audit and administrator assertions passed.
- 25 reported reservation assertions passed.
- Successful Python compilation.
- Successful Git diff validation.
- Successful MySQL connectivity.
- Successful inspection of all six required database tables.

The assertion counts include repeated checks and do not represent 124 unique test cases.

Functional regression tests used isolated SQLite databases. On 12 December 2026, all 11 additional functional cases passed. The isolated MySQL concurrent reservation test, local response-time checks and database restart comparison also passed. Test catalogue: 72/72 PASS; 0 PARTIAL; 0 NOT TESTED. Full fresh-install reproduction is outside the recorded evidence.

## 11. Configuration and Change Management

Git is used to track application source code and project documentation.

The individual project is maintained on the isl027 branch within its assigned project directory.

The following change management approach is applied:

1. Identify the reason for a proposed change.
2. Review affected requirements and source files.
3. Keep the change limited to the relevant functionality.
4. Verify the modified code.
5. Rerun affected regression checks.
6. Update the associated documentation.
7. Review changes before committing them.

Private database credentials, virtual environments, temporary archives and unnecessary generated files must not be included in the final submission.

After the application verification stage, the implementation is kept stable. Additional changes should be limited to necessary defect corrections or verified requirement inconsistencies.

## 12. Final Delivery Plan

The project deliverables and acceptance criteria are defined in Section 3. The final academic package consists of the working application, requirements and planning documents, use cases, UML and database models, verification evidence, report with AI usage declaration and appendices, presentation slides, and the reviewed source repository.

The delivery procedure includes checking documentation against the implementation, preparing the report and slides, rehearsing the working-system demonstration, inspecting the repository for private configuration files, and submitting the required materials.
