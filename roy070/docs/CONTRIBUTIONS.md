# Contributions and prior-work disclosure

This repository is the course edition of the FINN online banking project. It was prepared using the existing public repository `Shudipto-creator/FINN` as a technical starting point.

The earlier repository contains commits from multiple contributors. The course edition preserves the PWA workspace and introduces a separate PostgreSQL-based backend and integration flow. The copied workspace is not represented as newly authored from scratch.

Before submission, the student must verify this record against the actual work performed and the instructor's directions. Keep prior contributors credited where their code or design remains. Do not claim sole authorship of retained third-party contributions. Obtain instructor approval for reuse of collaborative code and include the original repository link in the project documentation.

## Course-edition implementation work

The course edition includes newly written or materially rewritten code for:

- PostgreSQL configuration, SQLAlchemy models and Alembic migration.
- Registration, email ownership verification, password authentication and server-side sessions.
- Account, beneficiary and transfer API routes.
- Atomic internal transfers, decimal money handling and idempotency.
- Firebase email-link identity verification and one-time operation challenges.
- Administrator approval, account controls, limits, audit review and reconciliation.
- React customer and administrator pages integrated with the API.
- PostgreSQL statement import models and migration, authenticated CSV and TXT analysis routes, duplicate protection, category totals, recurring payment estimates, integration tests and PWA integration.
- Optional local read only AI assistant, customer scoped context and conversation tables, local model status checks, PWA chat integration and ownership and no side effect tests.
- Automated tests, CI workflow, Docker setup and technical documentation.

The retained PWA folder needs a file-level comparison before submission. This list is a summary, not a substitute for a Git diff or an authorship check.

## GitHub attribution

The Git history in this course repository records commits made through the connected GitHub account. Commit authorship records are not proof that every line is solely original work. The documentation should disclose the previous repository, team contributions that remain, and any AI-assisted coding.
