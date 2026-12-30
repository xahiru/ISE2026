# GitHub Workflow — Local Development and Final Submission

## Repository configuration
- Student Fork / `origin`: `https://github.com/Abudy512/ISE2026.git`
- Teacher repository / `upstream`: `https://github.com/xahiru/ISE2026.git`
- Student's assigned working branch: `alm042`
- Do all project development on `alm042` unless the student explicitly approves a different branch.

The student has configured the Fork's default branch as `alm042` and intends to clone only that branch. Verify the actual local setup; do not assume it is correct.

**Workspace rule:** the Git repository root is `D:\projects\alm042\ISE2026`, but the student project workspace is `D:\projects\alm042\ISE2026\alm042`. All project files must live under `alm042/`. Stage explicit paths under `alm042/`; never use `git add .`, never stage the repository root, and never stage another student's folder.

## Remote meanings
- `origin` is the student's Fork. It is the eventual push target, used only once at final submission after explicit authorization.
- `upstream` is the teacher's original repository. It is for checking/fetching teacher updates only.
- Never push to `upstream`.
- Never assume that changing a Fork's default branch deleted other branches from GitHub.

## Push policy

- Development happens locally. Local commits are allowed.
- Do **not** push during development.
- Push only after the entire project is complete, tested, reviewed, and the student explicitly authorizes final submission.
- The only permitted push target is `origin alm042`. Never push to `upstream`.
- Never force-push or rewrite history.

## Read-only verification commands
```powershell
git status --short --branch
git branch --show-current
git remote -v
git branch -a
```

Expected:
- Current branch: `alm042`
- `origin` points to `https://github.com/Abudy512/ISE2026.git`
- If configured, `upstream` points to `https://github.com/xahiru/ISE2026.git`

If `upstream` is not configured, report that. Do not add it automatically. Ask the student before changing remotes.

## Required end-of-phase commit handoff
**Every completed phase must end with a commit handoff.** The agent must prepare a concise, ready-to-copy commit plan for the student.

Include:
1. Phase number and purpose of the commit.
2. Exact list of intended files to commit.
3. A check that no password, token, private key, credentials file, local configuration, build output, or unrelated file is included.
4. Exact commands, using explicit paths rather than `git add .`.
5. A conventional commit message.
6. No push command. Phase handoffs are local commits only.

Example format (adapt paths and message to the actual files changed; do not blindly reuse this example):

```powershell
git status --short --branch -- alm042
git add alm042/README.md
git diff --cached -- alm042
git commit -m "docs: update project documentation"
```

Only include files that actually changed and are safe to commit. If a file is already tracked and modified, `git add <path>` is still appropriate. If there are no changes to commit, say so and do not invent a commit.

## The student executes Git write operations
The agent must **never execute** these commands:
- `git add`
- `git commit`
- `git push`
- `git pull`
- `git merge`
- `git rebase`
- `git reset`
- `git clean`
- Any force-push or history-rewriting command

The agent only prepares the commands and message. The student reviews, copies, and runs them. After the student reports the result, the agent may verify using read-only commands.

Do not tell the student a commit or push succeeded unless they ran it and supplied evidence.

## Commit cadence
- Prepare one commit handoff at the end of every phase.
- Keep each commit focused on that phase; avoid mixing unrelated work.
- Prefer messages such as:
  - `docs: complete phase 0 environment audit`
  - `chore: initialize spring boot project`
  - `docs: define system requirements and design`
  - `feat: implement rental management backend`
  - `feat: integrate role-based frontend`
  - `test: add rental workflow test coverage`
- Adapt the message to actual work; never claim features were completed if they were not.
- Phase handoffs use local commits only. Do not include a push command.

## Final submission push (only after explicit authorization)

Do not push during development. When the student explicitly authorizes final submission, review the local commits and push them to the student's fork:

```powershell
git status --short --branch -- alm042
git log --oneline origin/alm042..alm042
git push origin alm042
```

Never push to `upstream`, never force-push, and never rewrite history.

## Upstream updates
Do not merge teacher updates automatically. If the student asks to synchronize with the teacher:
1. Inspect `git status` and ensure the working tree is clean.
2. Verify the `upstream` URL and current branch.
3. Fetch only the relevant branch after the student approves.
4. Review the differences before proposing merge/rebase.
5. Explain possible conflicts and ask for approval before integration.
6. Never push to `upstream`.

## Secret protection
- Keep database credentials outside the repository.
- Never commit `C:\Users\pc\.ebike\mysql-credentials.txt`.
- Use environment variables or an untracked local configuration file for secrets.
- Ensure the project `.gitignore` at `alm042\.gitignore` excludes local credential/config files, IDE personal files where appropriate, and build outputs.
- Never stage the repository root or another student's folder. Always list explicit paths under `alm042/`.
- Before every commit, inspect staged changes with `git diff --cached`.
- If a secret may have been staged, stop and tell the student how to unstage it safely; do not print the secret value.
