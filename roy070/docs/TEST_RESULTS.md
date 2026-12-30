# FINN automated test results

## Verified commit

- Commit: `d941b2f02924f103f2900b5f3bd0977bd7982f4f`
- Workflow: FINN CI
- Run: https://github.com/Shudipto-creator/Online-Banking-System/actions/runs/49347606995
- Result: Success
- Date: 14 December 2026

## Job results

| Job | Result | Evidence |
|---|---|---|
| Backend tests on PostgreSQL | Passed | PostgreSQL 16 service, Alembic migration to head and Pytest |
| FINN PWA build | Passed | npm install and Vite production build in web-app |

## Backend test output

`89 passed, 1 warning in 61.07 seconds.`

The warning was a dependency deprecation warning from the test environment. No tests failed.

The test suite includes the banking authentication, session, account, transfer, beneficiary, notification, audit and configuration tests. It also includes statement import parsing, duplicate file handling, customer ownership isolation, currency and reporting checks, plus local AI assistant authentication, context isolation, conversation privacy and read only state checks.

## Scope of this result

The automated workflow validates the commit listed above. It does not exercise a live Firebase project, a real email inbox, a deployed HTTPS domain, production credentials, a live LM Studio model or any real banking provider. The assistant tests mock the model response, so they verify the API boundary and data access but do not measure the answer quality or safety of a particular downloaded model.

A manual demonstration is still required for Firebase email delivery and local model inference. Use synthetic financial data only.

Re-run the workflow after any source change. Use the run associated with the final commit as the result included in the submission.
