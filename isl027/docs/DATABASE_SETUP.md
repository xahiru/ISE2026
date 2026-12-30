# Database Setup and Management

**Project:** LabReserve Academic - University Laboratory Equipment Reservation and Maintenance Management System

**Project Type:** Software Engineering Final Project

## 1. Database Overview

LabReserve Academic uses MySQL as its primary relational database. The database stores user accounts, laboratory information, equipment records, reservations, maintenance reports and notifications.

Flask-SQLAlchemy is used to define database models and manage database operations. PyMySQL provides the connection between the Python application and MySQL.

## 2. Database Environment

| Component | Technology |
| --- | --- |
| Database Management System | MySQL 8 |
| Database Name | labreserve_academic |
| Database Host | 127.0.0.1 |
| Default Port | 3306 |
| Programming Language | Python 3.11 |
| ORM | Flask-SQLAlchemy |
| Database Driver | PyMySQL |
| Character Set | utf8mb4 |
| Transaction Isolation | READ COMMITTED |
| Database Management Tool | MySQL Workbench |

## 3. Database Structure

The database contains six relational tables.

| Table | Primary Key | Purpose |
| --- | --- | --- |
| users | id | Stores user identities, password hashes, roles and account activation status. |
| laboratories | id | Stores laboratory names and locations. |
| equipment | id | Stores equipment details, laboratory associations and operational status. |
| reservations | id | Stores booking schedules, reviewer information and circulation records. |
| maintenance | id | Stores equipment issue reports and resolution information. |
| notifications | id | Stores user-specific messages and read status. |

### 3.1 Database Relationships

| Parent Table | Child Table | Foreign Key | Relationship |
| --- | --- | --- | --- |
| laboratories | equipment | lab_id | One-to-Many |
| equipment | reservations | equipment_id | One-to-Many |
| users | reservations | borrower_id | One-to-Many |
| users | reservations | reviewer_id | One-to-Many, optional reviewer |
| equipment | maintenance | equipment_id | One-to-Many |
| users | maintenance | reporter_id | One-to-Many |
| users | notifications | recipient_id | One-to-Many |

Each equipment item belongs to one laboratory. Each reservation belongs to one equipment item and one borrower. A reservation may have an assigned reviewer after a decision is recorded.

Maintenance reports are associated with equipment and their reporting users. Notifications belong to individual recipients.

### 3.2 Database Models

| Source File | Database Models |
| --- | --- |
| app/users.py | User, Notification |
| app/inventory.py | Laboratory, Equipment, Maintenance |
| app/booking.py | Reservation |

The SQLAlchemy models define the database columns, relationships and constraints used by the application.

### 3.3 Entity-Relationship Diagram

The EER diagram was reverse engineered from the actual MySQL schema using MySQL Workbench. It represents six tables, 41 columns and seven foreign keys.

- [Editable Workbench model](uml/LabReserve_ER_Diagram.mwb)
- [SVG export](uml/exports/LabReserve_ER_Diagram.svg)

## 4. Installation and Configuration

### 4.1 Prerequisites

The local environment requires:

- Python 3.11.
- MySQL Server 8.
- MySQL Workbench or the MySQL command-line client.
- The Python dependencies listed in requirements.txt.

Ensure that the MySQL service is running before starting the application.

### 4.2 Install Python Dependencies

Run the following commands from the isl027 directory.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

An existing configured virtual environment may be reused.

### 4.3 Create the Database

Open MySQL Workbench or the MySQL command-line client and execute:

```sql
CREATE DATABASE IF NOT EXISTS labreserve_academic
CHARACTER SET utf8mb4;
```

Confirm that the database exists:

```sql
SHOW DATABASES LIKE 'labreserve_academic';
```

Use a local MySQL account with the necessary permissions to create and access tables in this database.

The application requires the database name labreserve_academic.

### 4.4 Configure Environment Variables

For a new installation, create the local environment file:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
notepad .env
```

Do not overwrite an existing working environment file.

The configuration follows this format:

```dotenv
SECRET_KEY=replace_with_a_generated_secret_key
DATABASE_URL=mysql+pymysql://YOUR_USERNAME:YOUR_PASSWORD@127.0.0.1:3306/labreserve_academic
```

Replace the placeholders with valid local configuration values.

Generate a random secret key using:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Special characters in the database username or password must be URL-encoded when necessary.

The application loads its environment configuration through config.py.

The actual .env file must remain private and must not be committed to Git.

### 4.5 Initialize the Database

For a fresh database, run:

```powershell
python -m flask --app run:app init-db
```

The initialization command:

1. Creates the required database tables using the SQLAlchemy models.
2. Prompts for administrator credentials if no active administrator exists.
3. Creates sample laboratories and equipment if the laboratory table is empty.
4. Commits the initialization records to the database.

The initial administrator password must contain between 8 and 128 characters.

The administrator password is stored as a hash.

### 4.6 Initial Laboratory and Equipment Data

The fresh installation provides three sample laboratories.

| Laboratory | Location | Initial Equipment Count |
| --- | --- | ---: |
| Electronics | Room 101 | 5 |
| Physics | Room 102 | 5 |
| Materials | Room 103 | 5 |
| Total | 3 laboratory locations | 15 |

These records provide sample equipment for testing and demonstration.

They are not fixed system limits. Authorized users can manage equipment records through the application.

### 4.7 Start the Application

After configuring and initializing the database, run:

```powershell
python run.py
```

Open the application at:

http://127.0.0.1:5000/

Sign in using the administrator account created during initialization, or register a borrower account.

The application operates locally and generates a new session secret when started through run.py. Existing login sessions are invalidated after a server restart.

## 5. Database Migration Scripts

The project includes two SQL scripts for maintaining database schema compatibility.

| Script | Purpose |
| --- | --- |
| [upgrade_v2.sql](../scripts/upgrade_v2.sql) | Supports account identity and registration requirements. |
| [upgrade_history.sql](../scripts/upgrade_history.sql) | Supports reservation completion timestamps and history management. |

For a fresh installation, the initialization command creates the database tables using the current models. These migration scripts are only required when updating a compatible existing database.

Back up the database before applying any schema changes.

## 6. Data Integrity and Transaction Management

### 6.1 Identity Constraints

The users table includes unique constraints for registered email addresses and university IDs.

A check constraint requires each account to have at least one registered identity.

The application also validates registration and identity binding before saving account information.

### 6.2 Referential Integrity

Foreign-key relationships connect equipment, reservations, laboratories, maintenance reports and notifications.

These relationships maintain valid associations between related database records.

### 6.3 Reservation Conflict Prevention

The application checks the reservation interval against existing Pending, Approved and Out reservations for the same equipment.

Two reservation intervals conflict when:

- The existing reservation starts before the requested interval ends.
- The existing reservation ends after the requested interval starts.

Adjacent reservation intervals are permitted.

Equipment under maintenance is restricted from reservation and checkout operations.

### 6.4 Transaction Isolation and Row Locking

The database connection uses the READ COMMITTED transaction isolation level.

Equipment-level row locking is used in reservation and maintenance workflows. Related circulation and review operations also use locking before modifying reservation records.

The purpose is to coordinate operations involving the same equipment and reduce the risk of inconsistent updates.

Application transactions commit successful database changes. The shared database error handler rolls back failed database operations.

On 12 December 2026, an isolated MySQL concurrency test using InnoDB and READ COMMITTED returned HTTP 302 and 409 for two overlapping requests. Exactly one Pending reservation and one notification committed. This verifies the tested reservation conflict scenario.

### 6.5 Password and Configuration Protection

- Passwords are stored as hashes rather than plain text.
- Database credentials are maintained in the local environment file.
- The private environment file is excluded from version control.
- User permissions are validated by the application.
- Demonstration accounts should be used instead of real institutional credentials.

## 7. Database Verification

The database structure can be inspected using MySQL Workbench.

### 7.1 Verify Required Tables

```sql
USE labreserve_academic;

SHOW TABLES;
```

The required tables are:

```text
equipment
laboratories
maintenance
notifications
reservations
users
```

### 7.2 Verify Table Structures

```sql
DESCRIBE users;
DESCRIBE laboratories;
DESCRIBE equipment;
DESCRIBE reservations;
DESCRIBE maintenance;
DESCRIBE notifications;
```

### 7.3 Verify Application Connectivity

Run the following command from the project directory:

```powershell
python -c "from run import app; from app import db; from sqlalchemy import text; ctx=app.app_context(); ctx.push(); print(db.session.execute(text('SELECT 1')).scalar()); ctx.pop()"
```

A successful connection returns:

```text
1
```

### 7.4 Recorded Database Verification

The local MySQL verification performed on 12 December 2026 confirmed six tables, 41 columns and seven foreign keys. The following snapshot was retained unchanged across an application restart.

| Table | Records | Columns | Verification |
| --- | ---: | ---: | --- |
| users | 4 | 8 | Passed |
| laboratories | 3 | 3 | Passed |
| equipment | 15 | 6 | Passed |
| reservations | 3 | 12 | Passed |
| maintenance | 0 | 7 | Passed |
| notifications | 13 | 5 | Passed |
| Total | 38 | 41 | Passed |

These record counts represent a verification snapshot and may change during normal application usage.

Maintenance functionality was tested using temporary test records rather than the existing MySQL demonstration database.

Detailed functional test results are maintained in TEST_CASES.md.

## 8. Backup and Recovery

MySQL Workbench can be used to export the database before schema upgrades or significant database changes.

### 8.1 Database Backup

1. Open MySQL Workbench.
2. Select Server, then Data Export.
3. Select labreserve_academic.
4. Select the required tables.
5. Export the structure and data to a self-contained SQL file.
6. Store the backup in a private location outside the public repository.

A backup may also be created using mysqldump when the utility is available:

```powershell
mysqldump -u YOUR_USERNAME -p --single-transaction --databases labreserve_academic --result-file="$env:USERPROFILE\labreserve_backup.sql"
```

Enter the database password when prompted.

Database backups may contain user information and password hashes. They must not be included in the public repository.

### 8.2 Database Recovery

A backup can be restored through MySQL Workbench using the Data Import tool.

Restore operations should be performed only after confirming the target database and reviewing the backup contents.

Existing application records must not be overwritten without a verified backup and a clear recovery requirement.

## 9. Troubleshooting

| Issue | Possible Cause | Recommended Solution |
| --- | --- | --- |
| Cannot connect to MySQL | MySQL service is stopped. | Start the MySQL service and verify the configured port. |
| Access denied | Incorrect credentials or insufficient privileges. | Verify the local MySQL account and database permissions. |
| Unknown database | The required database has not been created. | Create labreserve_academic. |
| Missing SECRET_KEY | Environment configuration is incomplete. | Set a generated secret key in the private .env file. |
| Missing database tables | Initialization has not been performed. | Run the init-db command. |
| Unknown database column | An older schema is being used. | Inspect the schema and apply only the required upgrade. |
| Duplicate column or constraint | An upgrade has already been applied. | Inspect the existing schema before continuing. |
| Application port unavailable | Another process is using port 5000. | Stop the conflicting process before starting the application. |
| Login session expired after restart | The application generates a new session secret. | Sign in again. |

## 10. Database Scope and Limitations

The database is designed for a local academic prototype.

It supports the current application workflows, relational records, access-related account information and transaction management.

MySQL connectivity and the required schema have been verified. Functional regression testing was conducted using temporary SQLite databases.

Concurrent overlapping reservation handling and database persistence across an application restart were verified in the recorded scenarios. Complete fresh-install reproduction, backup restoration and other concurrent workflows are separate verification activities.

The system does not require a remote database server, external email service or university database integration.

## 11. Conclusion

The database design provides structured storage for the main laboratory management activities.

The six-table relational schema supports user management, equipment reservations, circulation, maintenance and notifications. Environment-based configuration and controlled initialization support local installation without exposing private database credentials.

The database models, upgrade scripts and verification procedures provide the foundation for maintaining the application and reviewing its data integrity.

