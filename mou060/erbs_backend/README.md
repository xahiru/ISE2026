# EBRS Backend

## Prerequisites

- Node.js 20 or newer
- npm
- PostgreSQL (required from Phase 2 onward)

## Phase 1 Setup

1. Copy `.env.example` to `.env`.
2. Replace every placeholder secret with a local value.
3. Install dependencies:

   ```text
   npm install
   ```

4. Start the development server:

   ```text
   npm run dev
   ```

5. Verify the health endpoint:

   ```text
   http://localhost:5000/api/v1/health
   ```

## Scripts

- `npm run dev` - Start the development server with Nodemon auto-restart.
- `npm start` - Start the server.
- `npm test` - Run automated tests.
- `npm run test:watch` - Run tests in watch mode.

## Environment

The server validates required environment variables at startup.

- `NODE_ENV`: `development`, `test`, or `production`
- `PORT`: HTTP listen port
- `JWT_SECRET`: At least 32 characters and not a placeholder
- `JWT_EXPIRES_IN`: JWT lifetime, for example `1d`
- `CLIENT_ORIGINS`: Comma-separated allowed browser origins
