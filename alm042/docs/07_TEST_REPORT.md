# EBRMS — Phase 5 Test Report

**Phase:** 5 — Integration, testing, and hardening
**Date:** 2026-12-06
**Environment:** Java 21 (Temurin 21.0.13.1), Spring Boot 3.5.16, Maven 3.9.16, MySQL 8.4.9
**Test isolation:** Integration tests create and use dedicated `phase5_*` tables through a test-only Hibernate naming strategy. They do not read or modify the main application tables.

---

## 1. Test summary

| Suite | Tests | Result |
|---|---:|---|
| Unit and slice tests | 17 | **PASS** |
| MySQL integration tests | 8 | **PASS** |
| **Total** | **25** | **PASS** |

Command executed with the MySQL password supplied through `DB_PASSWORD`:

```powershell
mvn -B test
```

Integration tests are guarded by `@EnabledIfEnvironmentVariable(named = "DB_PASSWORD")`. They ran in this verification because the variable was supplied; they are skipped only when no database password is available.

---

## 2. Automated test inventory

### Unit and slice tests

| Test class | Tests | Coverage |
|---|---:|---|
| `HealthControllerTest` | 1 | Public health endpoint |
| `RentalFeeCalculatorTest` | 8 | Minimum charge, HALF_UP rounding, proportional fees, minimum-disabled behavior |
| `RentalServiceTest` | 3 | Rental start, unavailable bicycle, return from snapshot |
| `PricingServiceTest` | 2 | Pricing activation, invalid currency rejection |
| `AuthServiceTest` | 3 | Duplicate username, valid login, invalid password |

### MySQL integration tests

| Test | Verified behavior | Result |
|---|---|---|
| `staticFrontendAssetsArePublic` | `/`, customer/admin/staff pages, CSS, and JS return HTTP 200 | PASS |
| `authenticationJwtAndRoleAuthorization` | Valid JWT accepted; customer blocked from admin (403); anonymous and invalid token blocked (401) | PASS |
| `rentalReturnUsesCapturedPricingSnapshotAndActivationCreatesHistory` | Old rental keeps 2.00 snapshot after new pricing; new rental uses 3.00/3600/min 4.00 and returns 4.00; history preserved | PASS |
| `concurrentRentalRequestsAllowOnlyOneWinner` | Two simultaneous rentals for one bicycle: exactly one succeeds, one is rejected; exactly one ACTIVE rental | PASS |
| `concurrentPricingActivationKeepsOneActiveConfiguration` | Two simultaneous activations serialize; two historical rows added; exactly one active configuration remains | PASS |
| `maintenanceWorkflowRestoresBicycleAvailability` | Report → OPEN; start → IN_PROGRESS; resolve with notes → RESOLVED; bicycle returns to AVAILABLE | PASS |
| `unavailableBicycleDoesNotCreatePartialRental` | Second rental is rejected; no extra rental or payment row is created; bicycle remains RENTED | PASS |
| `validationAuthorizationAndErrorResponsesAreConsistent` | 400 validation/malformed JSON/invalid enum; 409 duplicate username/station/bicycle; 403 customer pricing access | PASS |

---

## 3. Bugs found and fixed

### 3.1 Concurrent pricing activation deadlock

**Symptom:** Two simultaneous pricing activations produced a MySQL deadlock when the service locked the active row through the non-unique `active` index.

**Fix:** The pricing entity now maps the generated `active_marker` column as read-only, and the locking queries use `where p.activeMarker = 1`. This targets the unique `active_marker` index, so concurrent activations serialize without the InnoDB gap-lock deadlock.

**Regression evidence:** `concurrentPricingActivationKeepsOneActiveConfiguration` passes; exactly one active configuration remains and two new historical rows are created.

### 3.2 Integration test isolation

**Symptom:** Early integration-test setup conflicted with the user's manual-test data and attempted to insert a second active pricing configuration.

**Fix:** Added `Phase5NamingStrategy` and `schema-phase5.sql` so integration tests use dedicated `phase5_*` tables. The main application tables and the user's data are untouched. Temporary test tables were dropped after the run.

### 3.3 Test query targets

**Symptom:** Two test assertions queried the main `rentals`/`pricing_configs` tables instead of the isolated test tables.

**Fix:** Queries now target `phase5_rentals` and `phase5_pricing_configs`.

---

## 4. Manual browser testing

The user completed manual browser testing of the main application workflows and confirmed it. No additional browser-test details are recorded here. Browser automation was not used; the automated integration tests verify the API, security, data, and static-asset serving.

---

## 5. Remaining risks

- Concurrency tests use two simultaneous requests; they are not a high-load stress or soak test.
- Maintenance conflict testing covers one task per bicycle, not multiple simultaneous open tasks on the same bicycle.
- The schema is initialized from `schema.sql`; no versioned migration tool is used.
- Browser interaction is verified manually by the user, not by an automated browser suite.

---

## 6. Conclusion

All 25 automated tests pass against MySQL 8.4.9. The concurrent rental and pricing scenarios, snapshot protection, maintenance workflow, authorization, rollback behavior, and error responses all passed. No blocking defects remain for Phase 5 approval.
