# EBRS Backend

## Prerequisites

- Node.js 20 or newer
- npm
- PostgreSQL (required from Phase 2 onward)

## Setup

Run every command from the backend directory, not the repository root. From the repository root in PowerShell:

```powershell
Set-Location .\mou060\erbs_backend
Copy-Item .env.example .env
```

Edit `mou060\erbs_backend\.env` locally, replacing every placeholder, including the PostgreSQL connection URLs, JWT secret, Stripe Test Mode settings, and local administrator credentials. For Neon, use the pooled URL for `DATABASE_URL` and the direct (non-pooled) URL for `DIRECT_URL`. Never commit `.env` or send its secrets in chat.

Create an empty PostgreSQL database dedicated to EBRS, then run these commands from `mou060\erbs_backend`:

```powershell
npm install
npm run prisma:generate
npm run prisma:migrate
npm run prisma:seed
npm run dev
```

Verify the health endpoint:

```text
http://localhost:5000/api/v1/health
```

## Run with Docker

Docker Desktop and its Linux container engine must be running. Configure the backend `.env` with the Neon pooled `DATABASE_URL`, direct `DIRECT_URL`, and the required application secrets. The Compose service uses that Neon database; it does not start a local PostgreSQL container. The configured Neon database must already have the committed migrations applied. The container starts the API using the pooled URL; migrations are deliberately not run at startup because Prisma migrations require the direct URL.

From `mou060\erbs_backend` in PowerShell:

```powershell
docker compose up --build -d
docker compose ps
docker compose logs -f api
```

Once the container is healthy, check `http://localhost:5000/api/v1/health`. To stop it, press `Ctrl+C` if following logs, then run `docker compose down`. Set `DOCKER_PORT` in the shell or Compose `.env` to use a different host port; the app continues listening on port `5000` inside the container. When the schema changes, run `npm run prisma:deploy` from an environment that can reach the Neon direct endpoint before restarting the container.

## Troubleshooting

- `P1001` with `localhost:5432`: Prisma is still using a local PostgreSQL URL, but no local database server is running. Set `DATABASE_URL` and `DIRECT_URL` in the backend `.env` to the Neon pooled and direct URLs respectively, then retry `npm run prisma:deploy`.
- `P1001` with a Neon host from Docker: confirm pooling is enabled for the Neon endpoint and the pooled `DATABASE_URL` is reachable from Docker. For Neon endpoints that scale to zero, include `connect_timeout=30` in the pooled URL to allow time for compute to wake. Recreate the container after changing `.env`. `/api/v1/health` is a liveness check and does not guarantee that subsequent database queries can connect; inspect `docker compose logs api` when a database-backed request fails.
- `Invalid seed configuration: ADMIN_PASSWORD must be replaced`: Set `ADMIN_PASSWORD` in the backend `.env` to a unique local password of at least 12 characters. Do not use the example placeholder.
- `Invalid environment configuration: STRIPE_*`: Configure all Stripe variables listed below with Test Mode values. Live secret or publishable keys are rejected.
- `STRIPE_WEBHOOK_SIGNATURE_INVALID`: Confirm the server's `STRIPE_WEBHOOK_SECRET` matches the current endpoint secret printed by `stripe listen`, then restart the backend.
- Keep `.env` private and do not paste database URLs or passwords into chat. Rotate any database credential that has been exposed.

## Scripts

- `npm run dev` - Start the development server with Nodemon auto-restart.
- `npm start` - Start the server.
- `npm run build` - Check the server entry point for JavaScript syntax errors.
- `npm test` - Run automated tests.
- `npm run test:integration` - Run real-PostgreSQL API integration tests when `TEST_DATABASE_URL` is set; otherwise those suites are skipped.
- `npm run test:watch` - Run tests in watch mode.
- `npm run prisma:generate` - Generate Prisma Client.
- `npm run prisma:validate` - Validate the Prisma schema.
- `npm run prisma:migrate` - Create/apply a development migration.
- `npm run prisma:deploy` - Apply committed migrations.
- `npm run prisma:seed` - Seed development data and the configured administrator.

### Isolated PostgreSQL integration tests

These tests write and clean up records in the database specified by `TEST_DATABASE_URL`. Use a disposable local database, never the Neon development database:

```powershell
docker run --detach --rm --name ebrs-test-db `
  -e POSTGRES_USER=ebrs_test `
  -e POSTGRES_PASSWORD=temporary-local-test-only `
  -e POSTGRES_DB=ebrs_test `
  -p 127.0.0.1:55432:5432 postgres:16-alpine

$ready = $false
for ($attempt = 0; $attempt -lt 30; $attempt++) {
  docker exec ebrs-test-db pg_isready -U ebrs_test -d ebrs_test
  if ($LASTEXITCODE -eq 0) { $ready = $true; break }
  Start-Sleep -Seconds 2
}
if (-not $ready) { throw "Disposable PostgreSQL did not become ready" }

$env:TEST_DATABASE_URL = "postgresql://ebrs_test:temporary-local-test-only@127.0.0.1:55432/ebrs_test?schema=public&connect_timeout=30"
$env:DATABASE_URL = $env:TEST_DATABASE_URL
$env:DIRECT_URL = $env:TEST_DATABASE_URL
npm run prisma:deploy
npm run test:integration
docker stop ebrs-test-db
```

The integration suites skip when `TEST_DATABASE_URL` is unset. The test container stores no persistent project data and should be stopped after the run.

## Environment

The server validates required environment variables at startup.

- `NODE_ENV`: `development`, `test`, or `production`
- `PORT`: HTTP listen port
- `JWT_SECRET`: At least 32 characters and not a placeholder
- `JWT_EXPIRES_IN`: JWT lifetime, for example `1d`
- `CLIENT_ORIGINS`: Comma-separated allowed browser origins
- `DATABASE_URL`: PostgreSQL application connection URL
- `DIRECT_URL`: Direct PostgreSQL URL used for Prisma migrations; for Neon, use its non-pooled endpoint here and the pooled endpoint for `DATABASE_URL`. For a local PostgreSQL instance, both may use the same URL.
- `STRIPE_SECRET_KEY`: Required Stripe Test Mode secret key (`sk_test_...`); never expose it to Flutter.
- `STRIPE_PUBLISHABLE_KEY`: Required Stripe Test Mode publishable key (`pk_test_...`); this is the only Stripe key intended for the Flutter client.
- `STRIPE_WEBHOOK_SECRET`: Required signing secret (`whsec_...`) for the active webhook endpoint or local Stripe CLI listener.
- `STRIPE_CURRENCY`: Three-letter currency code. This project uses `CNY`.
- `ADMIN_NAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`: Local seed administrator values; never commit real credentials.

The seed creates or updates the administrator, a development station, a sample bicycle, and an initial pricing record. It hashes the administrator password and stores only a hash for the generated bicycle QR token. The QR token itself is never printed. Pricing records are retained as history; PostgreSQL enforces a single active pricing row. Partial unique indexes in the initial migration enforce at most one active rental per customer and bicycle.

## Authentication

Customer registration is available at `POST /api/v1/auth/register`; public registration always assigns the `CUSTOMER` role. Login is available at `POST /api/v1/auth/login`. Both return a signed bearer token and a safe user projection without the password hash. Send the token in the `Authorization: Bearer <token>` header to access `GET /api/v1/auth/me` and `POST /api/v1/auth/logout`.

Access tokens use HS256 and the configured `JWT_EXPIRES_IN` lifetime. Login is limited to 10 attempts per IP address per 15-minute window. Logout is stateless: the endpoint does not revoke a token; the client must discard it, and it remains usable until expiration.

## Users, stations, and bicycles

Authenticated users can read and update their own name and email at `/api/v1/users/me`. Administrators can list and view users and update only name/email; roles cannot be changed through these API endpoints.

Authenticated clients can list and view stations and bicycles. List endpoints accept `page` (default `1`) and `limit` (default `20`, maximum `100`). Bicycle filters include `status`, `stationId`, `minBattery`, and `search`; the available-bicycles list is always restricted to `AVAILABLE`.

Only administrators can create or update stations and bicycles. Deleting a station is rejected while bicycles are assigned to it. Deleting a bicycle retires it instead of removing rental history, and retirement is rejected while a rental is active. Creating a bicycle returns its new raw QR token once; `POST /api/v1/admin/bicycles/:id/qr-token` rotates it and also returns the raw value once. Only the SHA-256 token hash is stored, and ordinary bicycle responses omit QR material.

## Rentals

Customers submit either the raw 43-character base64url QR token or `ebrs://bicycle/<token>` to `POST /api/v1/rentals/scan` for a non-mutating preview. `POST /api/v1/rentals/start` rechecks availability and the customer's active rental inside a serializable transaction; rental ownership always comes from the JWT. Customers can read their active rental/history and end only their own active rental. Administrators can list and inspect rentals.

Rental start snapshots the active pricing values. On return, partial minutes round up (with a minimum of one billable minute). The usage fee is calculated with integer arithmetic and rounded half-up to cents; when configured, `maximumDailyFee` caps usage charges per 24-hour billing day, and the unlock fee is charged once. Completion, making the bicycle available, and creating a pending payment attempt occur in one transaction.

## Pricing and Stripe Test Mode payments

Authenticated clients can read the active pricing at `GET /api/v1/pricing`. Administrators update pricing with `PATCH /api/v1/admin/pricing`, supplying `unlockFee`, `pricePerMinute`, and `maximumDailyFee` (which may be `null`). Every update creates a new active pricing record and retires, but does not delete, the previous record; existing rentals keep the pricing snapshot captured when they started.

Stripe is configured in Test Mode only. The backend calculates the completed rental's fee, converts it to the configured currency's smallest unit, creates a PaymentIntent, and persists the PaymentIntent ID. The initial local payment remains `PENDING`; only a signature-verified Stripe webhook can change it to `PAID`, `FAILED`, or `CANCELLED`. Completing a rental makes its bicycle available before payment, and payment failure or cancellation does not reopen the rental.

### Stripe Dashboard and environment setup

1. In the Stripe Dashboard, switch to **Test mode** and obtain the test API keys from the API keys page.
2. Set `STRIPE_SECRET_KEY` (`sk_test_...`) and `STRIPE_PUBLISHABLE_KEY` (`pk_test_...`) in the ignored backend `.env`. Use only test keys; the application rejects live secret and publishable keys.
3. Keep `STRIPE_CURRENCY=CNY` unless the project currency is intentionally changed. Amounts are calculated by the backend; Flutter must not submit or override an amount.
4. Configure `STRIPE_WEBHOOK_SECRET` with the signing secret for the endpoint being used. Local development uses the secret from Stripe CLI; a deployed test endpoint uses the signing secret shown for that Dashboard webhook endpoint. These secrets are different per endpoint.
5. Restart the backend after changing `.env`. Do not put the secret key or webhook secret in Flutter, source control, logs, screenshots, or chat. Never store card numbers or CVC values.

For a deployed test backend, create a webhook endpoint in the Stripe Dashboard using the public HTTPS URL ending in `/api/v1/webhooks/stripe`. Subscribe it to:

- `payment_intent.succeeded`
- `payment_intent.payment_failed`
- `payment_intent.canceled`
- `payment_intent.processing`

The endpoint verifies Stripe's signature against the unmodified raw request body. It does not use customer authentication; the signature is its authentication mechanism.

### Payment API

PaymentIntent creation and customer history require `Authorization: Bearer <customer-token>`. The status endpoint permits the rental owner or an administrator.

#### Create a PaymentIntent

`POST /api/v1/payments/:rentalId/intent`

Call after the rental has been returned and completed. The request body may be empty; extra fields such as `amount` and `paymentStatus` are rejected. The backend checks rental ownership and completion, reads the saved final fee, and returns a PaymentIntent for Flutter's Stripe Payment Sheet.

Example response (amount is illustrative and is not supplied by the client):

```json
{
  "success": true,
  "message": "Payment intent created",
  "data": {
    "paymentId": "payment-id",
    "clientSecret": "pi_example_secret_example",
    "publishableKey": "pk_test_example",
    "amount": 4.1,
    "currency": "cny",
    "status": "PENDING"
  }
}
```

Pass `clientSecret` and `publishableKey` to Stripe's Flutter Payment Sheet. Treat the client secret as sensitive and do not log it. A successful Payment Sheet callback is not authoritative: the app must wait for the backend's verified webhook update before showing the payment as paid.

Repeated requests reuse the existing pending PaymentIntent. A retry after a definitive failed or cancelled attempt creates a new local attempt; an already-paid rental cannot be charged again through this endpoint.

#### Check payment status

`GET /api/v1/payments/:rentalId/status`

The rental owner or an administrator can use this endpoint to read the latest payment status from PostgreSQL. It does not accept a status from Flutter.

```json
{
  "success": true,
  "message": "Payment status",
  "data": {
    "payment": {
      "paymentId": "payment-id",
      "rentalId": "rental-id",
      "amount": 4.1,
      "currency": "cny",
      "paymentMethod": "STRIPE",
      "paymentStatus": "PENDING",
      "paidAt": null,
      "createdAt": "2026-12-06T00:00:00.000Z"
    }
  }
}
```

Statuses are `PENDING`, `PAID`, `FAILED`, and `CANCELLED`. A payment may remain `PENDING` while Stripe is processing it.

#### Payment history

`GET /api/v1/payments/history?page=1&limit=20&paymentStatus=PAID`

Customers receive only their own paginated payment records, including rental reference, amount, currency, local status, and payment date. `paymentStatus` is optional and accepts `PENDING`, `PAID`, `FAILED`, or `CANCELLED`. Administrators can use `GET /api/v1/admin/payments` with the same pagination and status filter, plus optional `rentalId` and `userId`.

### Local webhook forwarding and Test Mode flow

Install Stripe CLI using Stripe's official installation instructions, then authenticate it:

```powershell
stripe login
stripe listen --forward-to http://localhost:5000/api/v1/webhooks/stripe
```

Keep the listener running. It prints a local `whsec_...` signing secret; set that value as `STRIPE_WEBHOOK_SECRET` in the backend `.env` and restart the API. Do not copy the secret into this README. If the API uses a different host port, update the forwarding URL.

To exercise a full test payment:

1. Start the backend with a migrated PostgreSQL database and configured Test Mode keys; start the Stripe CLI listener in another terminal.
2. Start a bicycle rental and return it so the backend completes the rental and calculates its final fee.
3. In Flutter, call `POST /api/v1/payments/:rentalId/intent` and present the returned client secret with Stripe's Payment Sheet.
4. Use Stripe's official test card `4242 4242 4242 4242` for a successful test payment. For a generic decline, use `4000 0000 0000 0002`. Use any future expiry date and any valid test CVC/postal code requested by the sheet. These are test-only values; never enter a real card.
5. After Stripe delivers the webhook, call `GET /api/v1/payments/:rentalId/status` and confirm the server-side status. A failed payment leaves the rental `COMPLETED` and the bicycle `AVAILABLE`; retry by requesting a new intent after failure is recorded.

The webhook event ID is stored to make duplicate deliveries idempotent. Do not use a standalone synthetic `stripe trigger` event to verify a local payment record: it creates an unrelated PaymentIntent ID. Exercise the PaymentIntent created by this backend instead.

### Payment security boundaries

- The backend is authoritative for rental fees and payment status.
- Flutter receives only the publishable key and the PaymentIntent client secret; it never receives `STRIPE_SECRET_KEY` or `STRIPE_WEBHOOK_SECRET`.
- Only signature-verified Stripe events update payment status. Never mark a payment paid from a Flutter callback.
- PaymentIntent creation uses a stable idempotency key and prevents another successful payment record for an already-paid rental.
- Never store card numbers or CVC values. Use Stripe Test Mode and official test cards for development.

## Admin dashboard

Administrators can read database-backed statistics at `GET /api/v1/admin/dashboard/stats`. The response includes user totals by role, total stations, bicycle and rental totals by status, payment totals by status, and `paidAmount` as a two-decimal string. Paid amount includes only payment attempts with `PAID` status; pending and failed amounts are excluded. The statistics are read together in a repeatable-read transaction.

## API route summary

| Method | Endpoint | Access |
|---|---|---|
| GET | `/api/v1/health` | Public |
| POST | `/api/v1/auth/register`, `/api/v1/auth/login` | Public |
| GET, POST | `/api/v1/auth/me`, `/api/v1/auth/logout` | Authenticated |
| GET, PATCH | `/api/v1/users/me` | Authenticated |
| GET | `/api/v1/stations`, `/api/v1/stations/:id` | Authenticated |
| POST, PATCH, DELETE | `/api/v1/admin/stations`, `/api/v1/admin/stations/:id` | Admin |
| GET | `/api/v1/bicycles`, `/api/v1/bicycles/available`, `/api/v1/bicycles/:id` | Authenticated |
| POST, PATCH, DELETE | `/api/v1/admin/bicycles`, `/api/v1/admin/bicycles/:id` | Admin |
| POST | `/api/v1/admin/bicycles/:id/qr-token` | Admin |
| POST | `/api/v1/rentals/scan`, `/api/v1/rentals/start`, `/api/v1/rentals/:id/end` | Customer |
| GET | `/api/v1/rentals/active`, `/api/v1/rentals/history` | Customer |
| GET | `/api/v1/admin/rentals`, `/api/v1/admin/rentals/:id` | Admin |
| GET | `/api/v1/pricing` | Authenticated |
| PATCH | `/api/v1/admin/pricing` | Admin |
| POST | `/api/v1/payments/:rentalId/intent` | Customer |
| GET | `/api/v1/payments/:rentalId/status` | Rental owner or admin |
| GET | `/api/v1/payments/history` | Customer |
| POST | `/api/v1/webhooks/stripe` | Stripe signature |
| GET | `/api/v1/admin/payments` | Admin |
| GET | `/api/v1/admin/users`, `/api/v1/admin/users/:id` | Admin |
| PATCH | `/api/v1/admin/users/:id` | Admin |
| GET | `/api/v1/admin/dashboard/stats` | Admin |

Collection endpoints support pagination where documented above. Admin user, rental, and payment lists also support their documented filters.
