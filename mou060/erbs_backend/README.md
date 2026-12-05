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
