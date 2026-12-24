# Software Project Management Plan

## 1. Scope and Objectives
**Objective:** deliver a working web-based Hospital Management System prototype, with full documentation, by Week 16.

**Deliverables:** requirements documents, project plan, use cases, UML diagrams, working prototype, test cases, report (1,200+ words), slides (10+).

**Boundaries:** see the in-scope / out-of-scope lists in the System Overview.

## 2. Work Breakdown Structure (WBS)
1. Hospital Management System
   1. Requirements
      1. System overview
      2. Stakeholders and elicitation
      3. Functional requirements
      4. Non-functional requirements
   2. Project management
      1. Scope and WBS
      2. Schedule (Gantt)
      3. Resources and risks
   3. Analysis and design
      1. Use case diagram and descriptions
      2. User stories
      3. Activity diagrams (2+)
      4. Sequence diagrams (2+)
      5. Database design
   4. Implementation
      1. Project setup, database and login/roles
      2. Patient portal (registration, dashboard, profile)
      3. Doctors and appointments (browse, book, reschedule, cancel)
      4. Medical records and prescriptions
      5. Billing
      6. Admin functions
      7. Deployment and README
   5. Testing
      1. Test case design
      2. Test execution and bug fixing
   6. Delivery
      1. Report
      2. Slides
      3. Presentation rehearsal and pull request submission

## 3. Schedule
| ID | Task | Duration | Depends on | Milestone |
|---|---|---|---|---|
| T1 | Requirements | 1 week | - | M1: Requirements done |
| T2 | Project management plan | 3 days | T1 | |
| T3 | Use cases and user stories | 1 week | T1 | M2: Analysis done |
| T4 | UML diagrams | 1 week | T3 | M3: Design done |
| T5 | Database and UI design | 3 days | T3 | |
| T6 | Implementation | 3 weeks | T4, T5 | M4: Prototype done |
| T7 | Testing and fixes | 1 week | T6 | M5: Tests passed |
| T8 | Report and slides | 1 week | T4, T7 | M6: Documents done |
| T9 | Rehearsal and submission | 3 days | T8 | M7: Submitted |

(Gantt chart image: docs/project-management/gantt.png)

## 4. Resource Planning
| Type | Resource |
|---|---|
| People | 1 student (analyst, designer, developer, tester) |
| Languages / framework | Python, Flask, HTML/CSS |
| Database | SQLite |
| Tools | VS Code, Git, GitHub, draw.io (diagrams), browser |
| Hardware | Personal laptop |
| Time | Weeks until Week 16 |
| Testing | pytest (automated test cases) |

## 5. Risk Management
| ID | Risk | Probability | Impact | Mitigation |
|---|---|---|---|---|
| R1 | Time shortage | High | High | Build Must items first; drop Could items |
| R2 | GitHub connection problems | High | Medium | Commit locally, push when connected; keep a backup copy |
| R3 | Scope creep | Medium | High | Follow the scope; add nothing out of scope |
| R4 | Bugs found late | Medium | Medium | Test each module as it is built |
| R5 | Data loss or lost files | Low | High | Frequent commits and pushes |
| R6 | Inconsistency between code and diagrams | Medium | High | Reuse requirement IDs; review before submission |