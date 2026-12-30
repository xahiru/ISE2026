# EBRMS — Project Management

**Project:** Electric Bicycle Rental Management System (EBRMS)  
**Course context:** Software Engineering university final project  
**Document purpose:** Work Breakdown Structure, project schedule, risk register, and progress summary for Phase 6/7 planning.

> **Source basis:** This document uses the existing project documentation (`README.md`, `docs/00`, `docs/02`, `docs/05`, `docs/06`, `docs/07`) and the actual Git history. Completed dates are Git commit dates (UTC+08:00). No official project deadline, team allocation, or effort log is recorded in the repository; future dates and durations are clearly marked as estimates.

---

## 1. Work Breakdown Structure (WBS)

| WBS ID | Phase / Work Package | Main Deliverable | Status / Evidence |
|---|---|---|---|
| **1.0** | **Environment and Project Foundation** | Working project foundation | **Complete** |
| 1.1 | Environment readiness audit | Environment verification record in `docs/01` and Phase 0 checklist in `docs/02` | Complete — `070225a` (2026-12-05) |
| 1.2 | Spring Boot foundation | `pom.xml`, `EbrmsApplication`, health endpoint, application configuration | Complete — `1342602` (2026-12-05) |
| **2.0** | **Requirements and System Design** | Approved requirements and design baseline | **Complete** |
| 2.1 | Requirements, roles, permissions, use cases, user stories | `docs/05_REQUIREMENTS_AND_DESIGN.md` | Complete — `c8a8eda` (2026-12-05) |
| 2.2 | Pricing rule and administrator pricing management design | Pricing, history, and snapshot design in `docs/05` | Complete |
| 2.3 | Database and REST API design | Entity, relationship, and API contract sections in `docs/05` | Complete |
| 2.4 | UML diagrams | Use case, ER, activity, and sequence diagrams in `docs/06_UML_DIAGRAMS.md` | Complete — student verification still required |
| **3.0** | **Backend Implementation** | Spring Boot REST backend | **Complete** |
| 3.1 | Database schema and persistence | `schema.sql`, JPA entities, repositories | Complete — `f710d5a` (2026-12-06) |
| 3.2 | Authentication and authorization | Spring Security, JWT filter, BCrypt, role rules, exception handlers | Complete |
| 3.3 | User, station, and bicycle modules | Controllers, services, DTOs, repositories | Complete |
| 3.4 | Rental, pricing, and payment modules | Rental workflow, snapshot fee calculation, pricing history, simulated payment | Complete |
| 3.5 | Maintenance and dashboard modules | Maintenance workflow and administrator dashboard summary | Complete |
| 3.6 | Validation, error handling, and API documentation | Bean Validation, global error responses, OpenAPI/Swagger | Complete |
| **4.0** | **Frontend and Integration** | Role-based web interface | **Complete** |
| 4.1 | Shared authentication UI | Login and customer registration page (`index.html`, `auth.js`) | Complete — `77db762` (2026-12-06) |
| 4.2 | Customer dashboard | Find bicycle, simulated QR unlock, rentals, returns, payments, profile | Complete |
| 4.3 | Administrator dashboard | Users, bicycles, stations, rentals, payments, pricing, maintenance | Complete |
| 4.4 | Maintenance-staff dashboard | Assigned tasks, problem reports, maintenance history, profile | Complete |
| 4.5 | Styling and API integration | Green-and-white responsive CSS, shared API client, static asset serving | Complete |
| **5.0** | **Testing and Hardening** | Tested application and test report | **Complete** |
| 5.1 | Unit and slice tests | 17 automated tests | Complete — `ed6212f` (2026-12-06) |
| 5.2 | Integration and concurrency tests | 8 MySQL integration tests | Complete |
| 5.3 | Defect fixes and regression | Pricing-lock fix, snapshot/concurrency verification, `docs/07_TEST_REPORT.md` | Complete |
| **6.0** | **Documentation and Presentation** | Final report and presentation package | **Pending** |
| 6.1 | Final project report (minimum 1,200 words) | Final report document | Pending |
| 6.2 | UML diagram review and verification | Student-verified diagrams | Pending (student review) |
| 6.3 | Project management artifacts | This document (`docs/08_PROJECT_MANAGEMENT.md`) | In progress — WBS, schedule, risk register added |
| 6.4 | Presentation | At least 10 slides for a 10–15 minute presentation plus 2–3 minutes Q&A | Pending |
| 6.5 | Submission package | Complete source code ZIP or GitHub link, test cases, AI-assistance disclosure | Pending |
| **7.0** | **Final Packaging and Submission** | Final checked submission | **Pending** |
| 7.1 | Clean build and final regression | Final successful build and test run | Pending |
| 7.2 | README and setup review | Verified running and setup instructions | Pending |
| 7.3 | Secret and `.gitignore` review | Confirmation that no credentials or local-only files are tracked | Pending |
| 7.4 | Final commit, authorization, and submission check | Final submission checklist and push only after explicit authorization | Pending |

---

## 2. Project Schedule / Gantt Chart

### Schedule notes

- Completed dates below are **Git commit dates**, not measured task durations.
- The repository does not record actual effort hours or task start dates. Completed-phase durations are therefore marked **“Not recorded.”**
- The original repository commits `c6b4569` (2026-12-01 08:22) and `17edc37` (2026-12-05 17:57) are repository setup commits; the EBRMS implementation commits begin with `c77cf84` on 2026-12-05.
- **No official final-submission deadline is recorded in the project files.** Phase 6 and Phase 7 dates/durations below are **estimates only** and require student confirmation.

### Schedule table

| ID | Task / Phase | Recorded Date or Estimated Window | Duration | Depends On | Status / Milestone | Evidence |
|---|---|---|---|---|---|---|
| 1.1 | Workspace and documentation setup | 2026-12-05 22:09 (commit) | Not recorded | Initial repo | Completed | `c77cf84` |
| 1.2 | Phase 0 — Environment readiness audit | 2026-12-05 22:53 (commit) | Not recorded | 1.1 | Completed — **M0** | `070225a` |
| 1.3 | Phase 1 — Spring Boot foundation | 2026-12-05 22:53 (commit) | Not recorded | Phase 0 | Completed — **M1** | `1342602` |
| 2.1 | Phase 2 — Requirements and design | 2026-12-05 23:51 (commit) | Not recorded | Phase 1 | Completed — **M2** | `c8a8eda` |
| 3.1 | Phase 3 — Backend core | 2026-12-06 00:06 (commit) | Not recorded | Phase 2 | Completed — **M3** | `f710d5a` |
| 4.1 | Phase 4 — Frontend and integration | 2026-12-06 00:40 (commit) | Not recorded | Phase 3 | Completed — **M4** | `77db762` |
| 5.1 | Phase 5 — Testing and hardening | 2026-12-06 01:12 (commit) | Not recorded | Phase 4 | Completed — **M5** | `ed6212f` |
| 6.1 | Phase 6 — Report, UML, and presentation | **Est. 2026-12-15 to 2026-12-22** | **Est. 8 days** | Phase 5 and student approval | Pending — **M6 estimate** | `docs/02` Phase 6 |
| 6.2 | Final report writing | **Est. 2026-12-15 to 2026-12-18** | **Est. 4 days** | Phase 5 | Pending | `docs/00` requirements |
| 6.3 | Student review of UML diagrams | **Est. 2026-12-16 to 2026-12-17** | **Est. 2 days** | Phase 5 | Pending (student action) | `docs/06` |
| 6.4 | Presentation slides and Q&A preparation | **Est. 2026-12-18 to 2026-12-20** | **Est. 2 days** | 6.2, 6.3 | Pending | `docs/00` requirements |
| 6.5 | Submission package, test cases, AI disclosure | **Est. 2026-12-21 to 2026-12-22** | **Est. 2 days** | 6.2, 6.3, 6.4 | Pending | `docs/00`, `docs/02` |
| 7.1 | Phase 7 — Final packaging and submission | **Est. 2026-12-23 to 2026-12-26** | **Est. 4 days** | Phase 6 | Pending — **M7 estimate** | `docs/02` Phase 7 |

### Milestones

| Milestone | Description | Date / Estimate | Evidence |
|---|---|---|---|
| M0 | Environment readiness verified | 2026-12-05 22:53 | `070225a` |
| M1 | Spring Boot foundation complete | 2026-12-05 22:53 | `1342602` |
| M2 | Requirements and design complete | 2026-12-05 23:51 | `c8a8eda` |
| M3 | Backend core complete | 2026-12-06 00:06 | `f710d5a` |
| M4 | Frontend and integration complete | 2026-12-06 00:40 | `77db762` |
| M5 | Testing and hardening complete | 2026-12-06 01:12 | `ed6212f` |
| M6 | Report, verified diagrams, and presentation ready | **Est. 2026-12-22** | Estimate — requires confirmation |
| M7 | Final package ready for submission | **Est. 2026-12-26** | Estimate — requires confirmation |

### Gantt chart (visual schedule)

> Completed bars mark the recorded Git commit date only, not measured effort duration. Future bars are estimates.

```mermaid
gantt
    title EBRMS Project Schedule
    dateFormat YYYY-MM-DD
    axisFormat %Y-%m-%d

    section Completed
    Workspace and docs setup           :done, c1, 2026-12-05, 1d
    Phase 0 Environment audit          :done, c2, 2026-12-05, 1d
    Phase 1 Spring Boot foundation     :done, c3, 2026-12-05, 1d
    Phase 2 Requirements and design    :done, c4, 2026-12-05, 1d
    Phase 3 Backend core               :done, c5, 2026-12-06, 1d
    Phase 4 Frontend and integration   :done, c6, 2026-12-06, 1d
    Phase 5 Testing and hardening      :done, c7, 2026-12-06, 1d

    section Estimated (requires confirmation)
    Phase 6 Report, UML, presentation  :active, p6, 2026-12-15, 8d
    Phase 7 Final packaging            :p7, 2026-12-23, 4d
```

---

## 3. Project Risk Register

**Risk level scale:** High = High probability or High impact in a critical combination; Medium = moderate exposure; Low = limited exposure. Roles are project roles; the project is currently a solo student project, so the student owns all roles unless a team is assigned later.

| Risk ID | Description | Category | Probability | Impact | Risk Level | Mitigation Strategy | Responsible Role |
|---|---|---|---|---|---|---|---|
| R-01 | Incorrect rental fee calculation (rounding, minimum charge, or snapshot error) | Technical / Financial | Low | High | Medium | Pricing snapshot stored per rental; `RentalFeeCalculator` uses `BigDecimal` and `HALF_UP`; automated calculator and integration tests; regression tests before submission. | Backend Developer |
| R-02 | Two customers rent the same bicycle concurrently | Technical / Concurrency | Medium | High | High | Pessimistic locks on pricing and bicycle rows; transaction boundaries; concurrency test `concurrentRentalRequestsAllowOnlyOneWinner`; keep lock order documented. Residual: tests use two threads, not high-load stress. | Backend Developer |
| R-03 | Database transaction or locking failure (deadlock, timeout, partial update) | Technical / Database | Medium | High | High | `@Transactional` service boundaries; runtime-exception rollback; lock ordering; lock-failure responses mapped to 409; MySQL 8.4 integration tests; monitor logs. Phase 5 already fixed one pricing-lock deadlock. | Backend Developer |
| R-04 | Unauthorized access to role-protected functions | Security | Low | High | Medium | Spring Security role rules; JWT validation; BCrypt password hashing; 401/403 tests. Known residual: `JwtAuthenticationFilter` does not check `UserDetails.isEnabled()`, so a disabled account with an existing valid token may remain authorized until token expiry. Review/fix before final submission. | Backend Developer / Security Reviewer |
| R-05 | Incomplete testing or undetected defects | Quality / Testing | Medium | High | High | 17 unit/slice + 8 integration tests passed; user-confirmed manual browser testing; final regression in Phase 6/7; keep `docs/07_TEST_REPORT.md` updated. | Tester / QA |
| R-06 | Project schedule delays | Schedule / Management | Medium | Medium | Medium | Phase-by-phase workflow with explicit approval gates; small task increments; estimated Phase 6/7 windows with buffer; confirm actual deadline early. | Project Manager / Student |
| R-07 | Incomplete documentation or submission materials | Documentation / Submission | Medium | High | High | Use requirement checklist in `docs/00` and `docs/02`; minimum 1,200-word report; at least 10 slides; verify all diagrams; prepare source ZIP/GitHub link, test cases, and AI disclosure before Phase 7. | Documentation Lead / Student |
| R-08 | Administrator pricing change alters an existing rental fee | Technical / Business | Low | High | Medium | Rental snapshot fields; return calculates fee only from rental snapshot; test `rentalReturnUsesCapturedPricingSnapshotAndActivationCreatesHistory` passed. | Backend Developer |
| R-09 | Credential or secret exposure | Security | Low | High | Medium | Credentials stored outside repository; `.gitignore` excludes local secrets and IDE/build files; environment variables used; no passwords in reports; final secret scan in Phase 7. Local launcher stays outside repository. | Student / DevOps |
| R-10 | Database schema and application mismatch | Technical / Database | Low | Medium | Low | `schema.sql` initializes schema at startup; MySQL 8.4 integration tests; final clean build/test in Phase 7. Note: no versioned migration tool is currently used. | Backend Developer |

---

## 4. Project Progress

### Completed: Phases 0–5

| Phase | Work Completed | Evidence | Commit / Date |
|---|---|---|---|
| Phase 0 | Environment readiness audit and toolchain verification | `docs/01`, `docs/02` Phase 0 | `070225a` — 2026-12-05 22:53 |
| Phase 1 | Spring Boot 3.5.16 project foundation, health endpoint, Maven configuration | `pom.xml`, `src`, `README.md` | `1342602` — 2026-12-05 22:53 |
| Phase 2 | Requirements, roles, pricing rule, database design, API contracts, UML diagrams | `docs/05`, `docs/06` | `c8a8eda` — 2026-12-05 23:51 |
| Phase 3 | MySQL schema, JWT authentication, role authorization, users/stations/bicycles/rentals/payments/maintenance/pricing/dashboard backend | `src/main/java`, `schema.sql` | `f710d5a` — 2026-12-06 00:06 |
| Phase 4 | Role-based HTML/CSS/JavaScript frontend, simulated QR unlock and payment, REST integration | `src/main/resources/static`, updated docs | `77db762` — 2026-12-06 00:40 |
| Phase 5 | Automated unit/slice and MySQL integration tests, concurrency and pricing-snapshot verification, pricing-lock fix | `docs/07_TEST_REPORT.md` | `ed6212f` — 2026-12-06 01:12 |

**Recorded test and verification evidence:**

- `docs/07_TEST_REPORT.md` records **25 automated tests passing**:
  - 17 unit/slice tests
  - 8 MySQL integration tests
- Automated coverage includes rental start/return, pricing snapshots, concurrent rental prevention, concurrent pricing activation, maintenance workflow, authorization, rollback, error handling, and static asset serving.
- User-confirmed manual browser testing of the main application workflows is recorded in `docs/02` and `docs/07`; no additional browser-test details were reported.
- Latest committed phase entry at the time of this document: `ed6212f` (`test: add phase 5 integration coverage and pricing lock fix`).

### Pending: Phase 6 — Report, UML, and Presentation

Phase 6 is **not complete**. Remaining work:

- Write the final project report (minimum 1,200 words).
- Review and verify UML diagrams personally (`docs/06_UML_DIAGRAMS.md` is still marked as draft for student review).
- Prepare the final presentation (at least 10 slides, 10–15 minutes, plus 2–3 minutes Q&A).
- Finalize test-case documentation and the submission package.
- Prepare AI-assistance disclosure as required by the course.
- Update this document's estimates with confirmed dates when available.

**Added in this document:** WBS, schedule, and risk register as project-management planning artifacts.

### Pending: Phase 7 — Final Packaging and Submission

Phase 7 is **not started**. Remaining work:

- Run final clean build and full test suite.
- Review README and setup instructions.
- Verify `.gitignore` and confirm no credentials or local-only files are tracked.
- Complete final submission checklist.
- Push to the student fork only after the entire project is complete and the student explicitly authorizes final submission.

### Not yet verified / requires student confirmation

- Actual Phase 6/7 deadlines and available effort hours.
- The estimated Phase 6 and Phase 7 dates/durations in this document.
- Risk probability and impact ratings are planning estimates and should be reviewed by the student.
- The student must personally understand and verify the UML diagrams and presentation claims before submission.

---

## 5. Source References

- `docs/00_PROJECT_OVERVIEW.md` — project scope, technical direction, university submission requirements.
- `docs/02_PHASES_AND_TASKS.md` — phase workflow, completed Phases 0–5, pending Phases 6–7.
- `docs/05_REQUIREMENTS_AND_DESIGN.md` — requirements, design, §9.5 technical locking risks.
- `docs/06_UML_DIAGRAMS.md` — draft UML diagrams.
- `docs/07_TEST_REPORT.md` — Phase 5 test results, bug fixes, remaining risks.
- `README.md` — status, running instructions, verification summary.
- Git history on branch `alm042` (commit dates and hashes used above).
