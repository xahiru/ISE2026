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

Edit `mou060\erbs_backend\.env` locally, replacing every placeholder, including the PostgreSQL connection URLs, JWT secret, and local administrator credentials. For Neon, use the pooled URL for `DATABASE_URL` and the direct (non-pooled) URL for `DIRECT_URL`.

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
- `Invalid seed configuration: ADMIN_PASSWORD must be replaced`: Set `ADMIN_PASSWORD` in the backend `.env` to a unique local password of at least 12 characters. Do not use the example placeholder.
- Keep `.env` private and do not paste database URLs or passwords into chat. Rotate any database credential that has been exposed.

## Scripts

- `npm run dev` - Start the development server with Nodemon auto-restart.
- `npm start` - Start the server.
- `npm run build` - Check the server entry point for JavaScript syntax errors.
- `npm test` - Run automated tests.
- `npm run test:watch` - Run tests in watch mode.
- `npm run prisma:generate` - Generate Prisma Client.
- `npm run prisma:validate` - Validate the Prisma schema.
- `npm run prisma:migrate` - Create/apply a development migration.
- `npm run prisma:deploy` - Apply committed migrations.
- `npm run prisma:seed` - Seed development data and the configured administrator.

## Environment

The server validates required environment variables at startup.

- `NODE_ENV`: `development`, `test`, or `production`
- `PORT`: HTTP listen port
- `JWT_SECRET`: At least 32 characters and not a placeholder
- `JWT_EXPIRES_IN`: JWT lifetime, for example `1d`
- `CLIENT_ORIGINS`: Comma-separated allowed browser origins
- `DATABASE_URL`: PostgreSQL application connection URL
- `DIRECT_URL`: Direct PostgreSQL URL used for Prisma migrations; for Neon, use its non-pooled endpoint here and the pooled endpoint for `DATABASE_URL`. For a local PostgreSQL instance, both may use the same URL.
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

## Pricing and simulated payments

Authenticated clients can read the active pricing at `GET /api/v1/pricing`. Administrators update pricing with `PATCH /api/v1/admin/pricing`, supplying `unlockFee`, `pricePerMinute`, and `maximumDailyFee` (which may be `null`). Every update creates a new active pricing record and retires, but does not delete, the previous record; existing rentals keep the pricing snapshot captured when they started.

After a rental is completed, its owner can call `POST /api/v1/payments/:rentalId/pay`. The simulation deterministically marks the attempt `PAID` by default. In `NODE_ENV=test` only, `{ "simulateFailure": true }` makes that attempt `FAILED`; the option is rejected in production. The first call settles the pending attempt created when the rental ended. A retry after a failed attempt creates a new payment record. Payment status is independent of rental and bicycle status; this simulator does not process real money.

Customers can read their own paginated `GET /api/v1/payments/history`; administrators can inspect paginated payment records at `GET /api/v1/admin/payments`, optionally filtering by `paymentStatus`, `rentalId`, or `userId`.

## Admin dashboard

Administrators can read database-backed statistics at `GET /api/v1/admin/dashboard/stats`. The response includes user totals by role, total stations, bicycle and rental totals by status, payment totals by status, and `paidAmount` as a two-decimal string. Paid amount includes only payment attempts with `PAID` status; pending and failed amounts are excluded. The statistics are read together in a repeatable-read transaction.
