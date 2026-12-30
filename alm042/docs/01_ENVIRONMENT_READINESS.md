# Phase 0 — Environment Readiness Audit

## Purpose
Verify that the Windows development environment is ready for the EBRMS project. **Phase 0 is an audit only.** Do not create the Spring Boot application, write application source code, install software, or modify system configuration.

**Workspace rule:** the Git repository root is `D:\projects\alm042\ISE2026`, but the student project workspace is `D:\projects\alm042\ISE2026\alm042`. All project files belong inside `alm042`, not in the repository root. Do not touch files belonging to other students.

## Known environment information supplied by the student
Treat these as reported facts to verify where possible, not as permission to change anything.

- Windows 11 Pro 25H2, x64.
- Java 21 Temurin at `C:\Program Files\Eclipse Adoptium\jdk-21.0.13.102-hotspot`.
- Maven 3.9.16 at `C:\Program Files\Apache\apache-maven-3.9.16`.
- MySQL 8.4.9 LTS service `MySQL84`, classic port 3306.
- MySQL 8.4 client 8.4.9.
- Git 2.56.1.windows.2.
- OpenCode 2.4.2; model selection is controlled by the student.
- IntelliJ IDEA Community Edition 2025.1.3 and Visual Studio Code installed.
- Other versions intentionally coexist: Temurin JDK 17.0.21.1, JDK 24.0.1, JDK 27.0.1.1, and MySQL 26.10.0 service `MySQL2610` on port 3307.
- Database `ebike_rental` exists, uses utf8mb4, and is currently empty.
- Database application account `ebike_app` exists and is scoped to `ebike_rental`.
- JDBC URL for the project: `jdbc:mysql://127.0.0.1:3306/ebike_rental`.
- MySQL credentials are stored outside the repository at `C:\Users\pc\.ebike\mysql-credentials.txt`.
- Use `DB_USERNAME` / `DB_PASSWORD` environment variables or an untracked local properties file. Never print, read aloud, copy into reports, or commit secrets.

## Required read-only checks
Run checks from PowerShell / terminal as appropriate and record the actual output or a concise result:
1. Confirm the project workspace (`D:\projects\alm042\ISE2026\alm042`) and the Git repository root (`D:\projects\alm042\ISE2026`). They are different folders and must not be confused.
2. `git status --short --branch`
3. `git branch --show-current` — expected `alm042`.
4. `git remote -v` — expected `origin` to point to the student's Fork. If `upstream` exists, it should point to the teacher repository.
5. `git branch -a` — confirm the available branch refs without switching branches.
6. `java -version`
7. `javac -version`
8. `mvn -version`
9. `git --version`
10. `mysql --version`
11. Check MySQL 8.4 service status without changing it. Distinguish the `MySQL84` service from `MySQL2610`.
12. Check whether port 3306 is listening, without changing firewall or service configuration.
13. Check whether `ebike_rental` and the `ebike_app` account are usable only if safe credentials are already available through the student's existing environment. Never ask the student to paste a password into chat or print it in terminal output.
14. Check whether the expected Java 21 and Maven paths are configured. Do not alter PATH, JAVA_HOME, MAVEN_HOME, or IDE settings.
15. Note that IntelliJ Project SDK / Maven settings may require a manual visual check by the student.
16. Do not test database authentication by trying guessed passwords or using the root account.

## Safety restrictions — mandatory
- Do not install, uninstall, upgrade, downgrade, repair, or reconfigure software.
- Do not reboot the computer.
- Do not start, stop, restart, or reconfigure Windows services.
- Do not change firewall rules, environment variables, system PATH, registry, MySQL configuration, or IDE settings.
- Do not modify, delete, migrate, or seed any database.
- Do not touch MySQL 26.10 / `MySQL2610` / port 3307.
- Do not uninstall JDK 17, 24, or 27.
- Do not delete or modify `C:\ProgramData\MySQL\MySQL Server 8.0`.
- Do not use `winget upgrade --all`.
- Do not install Docker, MongoDB, Redis, Python, frontend frameworks, or Node.js project dependencies.
- Do not create application source code or scaffold Spring Boot in Phase 0.
- Do not expose secrets. Do not open or copy the contents of the credentials file.
- Ask the student before any action that needs administrator privileges or changes the machine.

## Result classifications
For every check, use exactly one:
- **PASS** — verified successfully with evidence.
- **FAIL** — verified and did not meet the expected condition.
- **NOT TESTED** — not run.
- **MANUAL CHECK REQUIRED** — requires the student to inspect or perform it.

Do not mark an item PASS based only on the student's previously supplied description if it was not verified in this audit.

## Phase 0 evidence

Record each check as PASS / FAIL / NOT TESTED / MANUAL CHECK REQUIRED in the Phase 0 checklist in `02_PHASES_AND_TASKS.md`. Do not create separate environment report files; they are not required and are not university deliverables.

Do not place project files in the repository root. Do not overwrite unrelated files. Do not create application code.

At the end, prepare a local commit proposal as described in `04_GITHUB_WORKFLOW.md`. Do not execute Git commit or push yourself.
