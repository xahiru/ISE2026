# Project Phases and Task Checklist

## Mandatory phase workflow
Work on **one phase at a time**. The student must explicitly approve each next phase.

**Workspace rule:** the Git repository root is `D:\projects\alm042\ISE2026`, but the student project workspace is `D:\projects\alm042\ISE2026\alm042`. All project files (documentation, source code, scripts, tests, reports, and configuration) must be created inside `alm042`. Never create project files in the repository root and never touch another student's folder. Stage explicit paths under `alm042/`; never use `git add .`.

For every phase:
1. Read the relevant project documents and inspect the current repository before changing anything.
2. Confirm the phase scope and list the intended tasks.
3. Complete only the approved phase.
4. Test the work and collect evidence. Never claim success without verification.
5. Update the relevant documentation and this checklist.
6. Produce a phase completion report: what changed, files created/modified, tests run, results, known issues, and remaining work.
7. Prepare a local Git commit proposal using the rules in `04_GITHUB_WORKFLOW.md`. Include a ready-to-copy commit message and exact local commit commands. Do not include a push command during development.
8. **Do not run `git add`, `git commit`, or `git push` on the student's behalf.** The student will review and execute the commands manually.
9. Stop and ask for explicit approval before starting the next phase.

Do not bundle tasks from later phases into the current phase.

## Phase 0 — Environment readiness audit
**Status: complete.**
- [x] Confirm project workspace `ISE2026\alm042`, Git repository root `ISE2026`, and current branch `alm042`.
- [x] Verify Git remotes and branch (`origin` verified; `upstream` not configured).
- [x] Verify Java 21, javac, Maven, Git, and MySQL client versions.
- [x] Check MySQL84 service and port 3306 read-only.
- [x] Verify database connectivity with `ebike_app` using safe credentials; never expose secrets.
- [x] Identify IDE settings that need manual confirmation.
- [x] Confirm IntelliJ Project SDK `temurin-21`, language level Java 21, Maven home 3.9.16, and Temurin 21 Maven importer.
- [x] Prepare a local commit proposal for the student.
- [x] Stop and request approval for Phase 1.

## Phase 1 — Spring Boot project foundation
**Status: complete (awaiting approval for Phase 2).**
- [x] Confirm project structure and exact Spring Boot version compatibility (Spring Boot 3.5.16 on Java 21).
- [x] Scaffold the Java 21 / Spring Boot application inside `D:\projects\alm042\ISE2026\alm042` (not in the repository root).
- [x] Configure Maven dependencies appropriate to the agreed stack.
- [x] Configure local database settings without committing secrets.
- [x] Add health endpoint and basic application configuration.
- [x] Run Maven build and start the application locally.
- [x] Verify health endpoint and startup logs.
- [x] Update docs and prepare commit proposal; wait for student approval before Phase 2.

## Phase 2 — Requirements and system design
**Status: complete.**
- [x] Refine functional and non-functional requirements.
- [x] Define roles, permissions, use cases, and acceptance criteria.
- [x] Confirm rental pricing rounding/minimum-charge rule (Option A: proportional, HALF_UP, 2.00 RMB minimum).
- [x] Design administrator-configurable pricing, pricing history, and per-rental pricing snapshots.
- [x] Design database entities and relationships.
- [x] Plan REST API contracts.
- [x] Create the required diagrams. The student must still understand and verify them before the final report and presentation.
- [x] Update documentation and prepare commit proposal; wait for approval.

## Phase 3 — Database and backend core
**Status: complete (awaiting approval for Phase 4).**
- [x] Implement database schema and migrations (`schema.sql` initializes the MySQL schema on startup).
- [x] Implement authentication and role-based authorization (JWT, BCrypt, role rules).
- [x] Implement users, bicycles, stations, rentals, payments, maintenance, pricing, and dashboard modules.
- [x] Enforce bicycle availability and concurrent-rental safety (pessimistic pricing/bicycle locking implemented; simultaneous stress test remains scheduled for Phase 5).
- [x] Implement return station capture and snapshot-based fee calculation.
- [x] Add validation, consistent error responses, and API documentation.
- [x] Add automated tests and run them (17 tests passing, plus a real MySQL end-to-end run).
- [x] Update docs and prepare commit proposal; wait for approval.

## Phase 4 — Frontend and integration
**Status: complete.**
- [x] Implement green-and-white dashboard UI with left sidebar.
- [x] Implement role-specific pages and navigation.
- [x] Connect frontend to REST APIs.
- [x] Implement simulated QR unlock and payment flows.
- [x] Verify login, role redirects, rental, return, and payment flows end-to-end. Automated API, static-page, JavaScript-syntax, and HTML/JS consistency checks passed; the user confirmed manual browser testing of the main workflows.
- [x] Update docs and prepare commit proposal; wait for approval.

**Verification distinction:** Automated checks were executed by the development assistant. Browser testing of the main workflows was performed manually by the user, who confirmed it; no additional browser-test details are recorded here.

## Phase 5 — Testing and hardening
**Status: complete (awaiting approval for Phase 6).**
- [x] Test normal, invalid, boundary, and authorization scenarios.
- [x] Test simultaneous rental attempts for one bicycle.
- [x] Test fee calculation and return to a different station.
- [x] Fix verified defects and rerun regression tests.
- [x] Review secret handling, validation, and error messages.
- [x] Update test report and prepare commit proposal; wait for approval.

**Verification distinction:** 25 automated tests were executed by the development assistant and passed. The user confirmed manual browser testing; no additional browser-test details are recorded. See `07_TEST_REPORT.md`.

## Phase 6 — Report, UML, and presentation
Only after explicit approval.
- [ ] Prepare the required project report (minimum 1,200 words).
- [ ] Identify stakeholders and document project scope and objectives.
- [ ] Document functional and non-functional requirements.
- [ ] Write at least three detailed use cases and user stories with acceptance criteria.
- [ ] Create at least two activity diagrams and at least two sequence diagrams.
- [ ] Prepare a Work Breakdown Structure (WBS), a Gantt chart, and a risk management plan.
- [ ] Document the working prototype and test cases.
- [ ] Prepare at least 10 presentation slides for a 10–15 minute presentation, plus 2–3 minutes of Q&A.
- [ ] Include the complete source code as a ZIP or GitHub link.
- [ ] Disclose AI assistance as required by the course.
- [ ] Ensure the student personally understands and verifies all diagrams and presentation claims; do not present AI-generated diagrams as independently designed or verified student work.
- [ ] Prepare commit proposal; wait for approval.

## Phase 7 — Final packaging and submission check
Only after explicit approval.
- [ ] Verify clean build and final tests.
- [ ] Review README and setup instructions.
- [ ] Check `.gitignore` and confirm no credentials or local-only files are tracked.
- [ ] Confirm the final state is ready to push; push only after explicit final-submission authorization.
- [ ] Confirm the teacher's repository has not been pushed to directly.
- [ ] Prepare final submission checklist and commit proposal.
- [ ] Stop and report final status.

## Global rules
- Do not use Docker.
- Do not introduce React, Vue, Angular, MongoDB, Redis, or Python.
- Do not add Node.js project dependencies.
- Do not commit passwords, tokens, private keys, local credential files, or machine-specific secrets.
- Do not push to GitHub during development. Push only after the entire project is complete, reviewed, and the student explicitly authorizes final submission.
- Local commits are allowed; never use `git add .`.
- Do not force-push, rewrite history, delete branches, or merge upstream changes without explicit approval.
- Do not switch away from `alm042` without explicit approval.
- Do not start a new phase until the student explicitly approves it.
