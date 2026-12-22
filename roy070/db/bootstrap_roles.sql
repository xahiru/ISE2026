-- Run as a PostgreSQL database owner. Pass the app role password with psql -v app_password=...
-- Example: psql -d finn -v ON_ERROR_STOP=1 -v app_password='strong-secret' -f db/bootstrap_roles.sql
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'finn_migrator') THEN
    CREATE ROLE finn_migrator LOGIN;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'finn_app') THEN
    CREATE ROLE finn_app LOGIN;
  END IF;
END $$;
ALTER ROLE finn_app PASSWORD :'app_password';
GRANT CONNECT ON DATABASE finn TO finn_app;
GRANT USAGE ON SCHEMA public TO finn_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO finn_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO finn_app;
ALTER DEFAULT PRIVILEGES FOR ROLE finn_migrator IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO finn_app;
ALTER DEFAULT PRIVILEGES FOR ROLE finn_migrator IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO finn_app;
-- Run Alembic using finn_migrator. Run the API using finn_app.
-- The app role is deliberately not granted ownership or schema DDL permissions.