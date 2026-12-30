from pathlib import Path
import sqlite3
import hashlib

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "hospital.db"


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def column_exists(conn, table_name, column_name):
    columns = conn.execute(
        f"PRAGMA table_info({table_name})"
    ).fetchall()

    return any(row["name"] == column_name for row in columns)


def add_column_if_missing(conn, table, column, definition):
    if not column_exists(conn, table, column):
        conn.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
        )


def init_db():
    conn = get_connection()

    try:
        user_sql_row = conn.execute(
            "SELECT sql FROM sqlite_master "
            "WHERE type='table' AND name='users'"
        ).fetchone()

        if user_sql_row and "'Nurse'" not in (user_sql_row["sql"] or ""):
            conn.commit()
            conn.execute("PRAGMA foreign_keys = OFF")

            conn.execute("ALTER TABLE users RENAME TO users_legacy")

            conn.execute("""
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(
                        role IN (
                            'Admin',
                            'Doctor',
                            'Receptionist',
                            'Patient',
                            'Nurse'
                        )
                    ),
                    full_name TEXT NOT NULL
                )
            """)

            conn.execute("""
                INSERT INTO users (
                    id, username, password_hash, role, full_name
                )
                SELECT
                    id, username, password_hash, role, full_name
                FROM users_legacy
            """)

            conn.execute("DROP TABLE users_legacy")
            conn.commit()
            conn.execute("PRAGMA foreign_keys = ON")

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(
                    role IN (
                        'Admin',
                        'Doctor',
                        'Receptionist',
                        'Patient',
                        'Nurse'
                    )
                ),
                full_name TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                age INTEGER,
                gender TEXT,
                phone TEXT,
                address TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS doctors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                specialization TEXT,
                phone TEXT,
                email TEXT
            );

            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                doctor_id INTEGER NOT NULL,
                appointment_date TEXT NOT NULL,
                appointment_time TEXT NOT NULL,
                reason TEXT,
                status TEXT DEFAULT 'Scheduled',
                FOREIGN KEY(patient_id) REFERENCES patients(id),
                FOREIGN KEY(doctor_id) REFERENCES doctors(id)
            );

            CREATE TABLE IF NOT EXISTS medical_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                doctor_id INTEGER,
                visit_date TEXT NOT NULL,
                diagnosis TEXT,
                notes TEXT,
                FOREIGN KEY(patient_id) REFERENCES patients(id),
                FOREIGN KEY(doctor_id) REFERENCES doctors(id)
            );

            CREATE TABLE IF NOT EXISTS prescriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                doctor_id INTEGER,
                medicine TEXT NOT NULL,
                dosage TEXT,
                instructions TEXT,
                prescription_date TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(patient_id) REFERENCES patients(id),
                FOREIGN KEY(doctor_id) REFERENCES doctors(id)
            );

            CREATE TABLE IF NOT EXISTS registration_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                age INTEGER,
                gender TEXT,
                phone TEXT NOT NULL,
                address TEXT,
                doctor_id INTEGER NOT NULL,
                visit_date TEXT NOT NULL,
                visit_time TEXT NOT NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                patient_id INTEGER,
                appointment_id INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                reviewed_at TEXT,
                FOREIGN KEY(doctor_id) REFERENCES doctors(id),
                FOREIGN KEY(patient_id) REFERENCES patients(id),
                FOREIGN KEY(appointment_id) REFERENCES appointments(id)
            );

            CREATE TABLE IF NOT EXISTS admission_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                requested_building TEXT NOT NULL,
                requested_ward TEXT NOT NULL,
                requested_room TEXT NOT NULL,
                reason TEXT,
                status TEXT NOT NULL DEFAULT 'Pending',
                approved_building TEXT,
                approved_ward TEXT,
                approved_room TEXT,
                admin_note TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                reviewed_at TEXT,
                FOREIGN KEY(patient_id) REFERENCES patients(id)
            );

            CREATE TABLE IF NOT EXISTS doctor_comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                doctor_user_id INTEGER,
                doctor_name TEXT NOT NULL,
                comment TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(patient_id) REFERENCES patients(id),
                FOREIGN KEY(doctor_user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_user_id INTEGER NOT NULL,
                recipient_user_id INTEGER NOT NULL,
                patient_id INTEGER,
                message TEXT NOT NULL,
                is_read INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(sender_user_id) REFERENCES users(id),
                FOREIGN KEY(recipient_user_id) REFERENCES users(id),
                FOREIGN KEY(patient_id) REFERENCES patients(id)
            );

            CREATE TABLE IF NOT EXISTS death_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                reported_by_user_id INTEGER NOT NULL,
                event_date TEXT NOT NULL,
                report_details TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Recorded',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(patient_id) REFERENCES patients(id),
                FOREIGN KEY(reported_by_user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS bills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                description TEXT,
                amount REAL NOT NULL,
                status TEXT DEFAULT 'Unpaid',
                bill_date TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(patient_id) REFERENCES patients(id)
            );

            CREATE TABLE IF NOT EXISTS password_reset_otps (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                otp_hash TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0,
                requested_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );
        """)

        add_column_if_missing(
            conn, "registration_requests",
            "requested_username", "TEXT"
        )

        add_column_if_missing(
            conn, "registration_requests",
            "requested_password_hash", "TEXT"
        )

        conn.execute("""
            CREATE TABLE IF NOT EXISTS emergency_contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                service_name TEXT NOT NULL UNIQUE,
                phone_number TEXT NOT NULL DEFAULT '',
                description TEXT,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        default_contacts = [
            ("Police / National Emergency", "999",
             "Bangladesh National Emergency Service."),
            ("Fire Service", "102",
             "Bangladesh Fire Service and Civil Defence."),
            ("Ambulance", "999",
             "National Emergency Service."),
            ("Electricity / Power Service", "16999",
             "Bangladesh Power Division."),
            ("Health Service Helpline", "16263",
             "Government health service helpline."),
            ("Hospital Emergency", "",
             "Hospital emergency contact."),
            ("Admin Contact Number", "",
             "Hospital administrator contact.")
        ]

        for service_name, phone_number, description in default_contacts:
            conn.execute("""
                INSERT OR IGNORE INTO emergency_contacts
                    (service_name, phone_number, description)
                VALUES (?, ?, ?)
            """, (service_name, phone_number, description))

        add_column_if_missing(
            conn, "patients", "user_id",
            "INTEGER REFERENCES users(id)"
        )

        add_column_if_missing(
            conn, "doctors", "user_id",
            "INTEGER REFERENCES users(id)"
        )

        conn.execute("""
            CREATE TABLE IF NOT EXISTS nurse_patient_assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nurse_user_id INTEGER NOT NULL,
                patient_id INTEGER NOT NULL,
                assigned_by_user_id INTEGER,
                assigned_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(nurse_user_id, patient_id),
                FOREIGN KEY(nurse_user_id) REFERENCES users(id),
                FOREIGN KEY(patient_id) REFERENCES patients(id),
                FOREIGN KEY(assigned_by_user_id) REFERENCES users(id)
            )
        """)

        demo_users = [
            ("admin", "admin123", "Admin", "System Administrator"),
            ("reception", "reception123", "Receptionist", "Front Desk"),
            ("patient", "patient123", "Patient", "Demo Patient"),
            ("nurse", "nurse123", "Nurse", "Demo Nurse"),
        ]

        for username, password, role, full_name in demo_users:
            conn.execute("""
                INSERT OR IGNORE INTO users (
                    username, password_hash, role, full_name
                )
                VALUES (?, ?, ?, ?)
            """, (
                username,
                hash_password(password),
                role,
                full_name
            ))

        conn.executescript("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_patients_user_id
            ON patients(user_id)
            WHERE user_id IS NOT NULL;

            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_doctors_user_id
            ON doctors(user_id)
            WHERE user_id IS NOT NULL;

            CREATE INDEX IF NOT EXISTS
            idx_appointments_patient
            ON appointments(patient_id);

            CREATE INDEX IF NOT EXISTS
            idx_appointments_doctor
            ON appointments(doctor_id);

            CREATE INDEX IF NOT EXISTS
            idx_messages_recipient
            ON messages(recipient_user_id, is_read);
        """)

        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()