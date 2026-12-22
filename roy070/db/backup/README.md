# Demo database backup

Create a synthetic demo backup after migrations and seeding:

```bash
pg_dump --format=custom --no-owner --no-acl "$DATABASE_URL" --file db/backup/finn-demo.dump
```

Restore into a disposable database:

```bash
pg_restore --clean --if-exists --no-owner --dbname "$RESTORE_DATABASE_URL" db/backup/finn-demo.dump
```

Generated database dumps are ignored by Git. Do not commit real customer data, secrets, or production backups.