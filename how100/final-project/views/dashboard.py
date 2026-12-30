import streamlit as st
import pandas as pd
from datetime import datetime

# DASHBOARD DESIGN
# ==========================================

def load_dashboard_style():

    st.markdown("""
    <style>

    /* Main Background */
    .stApp {
        background-color: #f4f7fb;
    }

    /* Main Title */
    .dashboard-title {
        font-size: 32px;
        font-weight: 800;
        color: #17365d;
        margin-bottom: 5px;
    }

    .dashboard-subtitle {
        color: #718096;
        font-size: 14px;
        margin-bottom: 25px;
    }

    /* Welcome Banner */
    .welcome-banner {
        background: linear-gradient(120deg, #17365d, #2878b5);
        padding: 25px;
        border-radius: 15px;
        color: white;
        margin-bottom: 25px;
        box-shadow: 0 5px 15px rgba(23, 54, 93, 0.15);
    }

    .welcome-banner h2 {
        color: white;
        margin: 0;
        font-size: 25px;
    }

    .welcome-banner p {
        color: #e2edfa;
        margin-top: 8px;
        margin-bottom: 0;
    }

    /* Statistics Cards */
    .stat-card {
        background: white;
        padding: 20px;
        border-radius: 13px;
        border: 1px solid #e5eaf1;
        box-shadow: 0 3px 10px rgba(0,0,0,0.04);
        margin-bottom: 15px;
        min-height: 115px;
    }

    .stat-label {
        color: #718096;
        font-size: 14px;
        font-weight: 600;
    }

    .stat-number {
        color: #17365d;
        font-size: 30px;
        font-weight: 800;
        margin-top: 10px;
    }

    /* Section Heading */
    .section-heading {
        color: #17365d;
        font-size: 21px;
        font-weight: 750;
        margin-top: 25px;
        margin-bottom: 15px;
    }

    /* Hide Streamlit Footer */
    footer {
        visibility: hidden;
    }

    </style>
    """, unsafe_allow_html=True)

# WELCOME HEADER
# ==========================================

def show_header(user):

    name = user["full_name"]
    role = user["role"]

    current_date = datetime.now().strftime("%d %B %Y")

    st.markdown(f"""
    <div class="welcome-banner">
        <h2>Welcome, {name} 👋</h2>
        <p>
            Hospital Management System |
            {role} Dashboard |
            {current_date}
        </p>
    </div>
    """, unsafe_allow_html=True)


# STATISTICS CARDS
# ==========================================

def show_metrics(conn, metrics, parameter=None):

    cols = st.columns(3)

    for i, (label, query) in enumerate(metrics):

        if parameter is None:
            count = conn.execute(query).fetchone()[0]
        else:
            count = conn.execute(query, parameter).fetchone()[0]

        with cols[i % 3]:

            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-label">{label}</div>
                <div class="stat-number">{count}</div>
            </div>
            """, unsafe_allow_html=True)


# RECENT APPOINTMENTS
# ==========================================

def show_recent_appointments(rows):

    st.markdown(
        '<div class="section-heading">📅 Recent Appointments</div>',
        unsafe_allow_html=True
    )

    if rows:

        df = pd.DataFrame([dict(r) for r in rows])

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        # Appointment Status Chart
        if "status" in df.columns:

            st.markdown(
                '<div class="section-heading">📊 Appointment Status Overview</div>',
                unsafe_allow_html=True
            )

            status_counts = (
                df["status"]
                .fillna("Unknown")
                .value_counts()
            )

            st.bar_chart(status_counts)

    else:

        st.info("No appointment records found.")


# MAIN DASHBOARD
# ==========================================

def show(conn, user):

    load_dashboard_style()

    st.markdown(
        '<div class="dashboard-title">🏥 Hospital Dashboard</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="dashboard-subtitle">'
        'Hospital Management System — Academic Demonstration Prototype'
        '</div>',
        unsafe_allow_html=True
    )

    role = user["role"]
    user_id = user["id"]

    show_header(user)

    # ADMIN DASHBOARD
    # ======================================

    if role == "Admin":

        st.markdown(
            '<div class="section-heading">📈 Hospital Overview</div>',
            unsafe_allow_html=True
        )

        metrics = [

            ("👥 Total Patients",
             "SELECT COUNT(*) FROM patients"),

            ("👨‍⚕️ Total Doctors",
             "SELECT COUNT(*) FROM doctors"),

            ("📅 Total Appointments",
             "SELECT COUNT(*) FROM appointments"),

            ("📋 Medical Records",
             "SELECT COUNT(*) FROM medical_records"),

            ("💊 Prescriptions",
             "SELECT COUNT(*) FROM prescriptions"),

            ("💰 Total Bills",
             "SELECT COUNT(*) FROM bills"),

            ("🏥 Admission Requests",
             "SELECT COUNT(*) FROM admission_requests"),

            ("✉️ Messages",
             "SELECT COUNT(*) FROM messages"),

            ("📄 Death Reports",
             "SELECT COUNT(*) FROM death_reports")
        ]

        show_metrics(conn, metrics)

        rows = conn.execute("""
            SELECT
                a.id,
                p.full_name AS patient,
                d.full_name AS doctor,
                a.appointment_date,
                a.appointment_time,
                a.status

            FROM appointments a

            JOIN patients p
                ON p.id = a.patient_id

            JOIN doctors d
                ON d.id = a.doctor_id

            ORDER BY a.id DESC
            LIMIT 10
        """).fetchall()

    # DOCTOR DASHBOARD
    # ======================================

    elif role == "Doctor":

        doctor = conn.execute("""
            SELECT id, full_name
            FROM doctors
            WHERE user_id=?
        """, (user_id,)).fetchone()

        if not doctor:

            st.warning("Your Doctor profile is not linked.")
            return

        doctor_id = doctor["id"]

        st.markdown(
            '<div class="section-heading">🩺 My Professional Overview</div>',
            unsafe_allow_html=True
        )

        metrics = [

            ("📅 My Appointments", """
                SELECT COUNT(*)
                FROM appointments
                WHERE doctor_id=?
            """),

            ("👥 My Patients", """
                SELECT COUNT(DISTINCT patient_id)
                FROM appointments
                WHERE doctor_id=?
            """),

            ("📋 My Medical Records", """
                SELECT COUNT(*)
                FROM medical_records
                WHERE doctor_id=?
            """),

            ("💊 My Prescriptions", """
                SELECT COUNT(*)
                FROM prescriptions
                WHERE doctor_id=?
            """)
        ]

        show_metrics(conn, metrics, (doctor_id,))

        rows = conn.execute("""
            SELECT
                a.id,
                p.full_name AS patient,
                a.appointment_date,
                a.appointment_time,
                a.status

            FROM appointments a

            JOIN patients p
                ON p.id = a.patient_id

            WHERE a.doctor_id=?

            ORDER BY a.id DESC
            LIMIT 10
        """, (doctor_id,)).fetchall()

    # NURSE DASHBOARD
    # ======================================

    elif role == "Nurse":

        st.markdown(
            '<div class="section-heading">👩‍⚕️ Nursing Overview</div>',
            unsafe_allow_html=True
        )

        metrics = [

            ("👥 Assigned Patients", """
                SELECT COUNT(DISTINCT patient_id)
                FROM nurse_patient_assignments
                WHERE nurse_user_id=?
            """),

            ("📅 Related Appointments", """
                SELECT COUNT(*)
                FROM appointments a

                JOIN nurse_patient_assignments n
                    ON n.patient_id = a.patient_id

                WHERE n.nurse_user_id=?
            """)
        ]

        show_metrics(conn, metrics, (user_id,))

        rows = conn.execute("""
            SELECT DISTINCT
                a.id,
                p.full_name AS patient,
                a.appointment_date,
                a.appointment_time,
                a.status

            FROM appointments a

            JOIN patients p
                ON p.id = a.patient_id

            JOIN nurse_patient_assignments n
                ON n.patient_id = p.id

            WHERE n.nurse_user_id=?

            ORDER BY a.id DESC
            LIMIT 10
        """, (user_id,)).fetchall()

    # RECEPTIONIST DASHBOARD
    # ======================================

    elif role == "Receptionist":

        st.markdown(
            '<div class="section-heading">🗂️ Reception Overview</div>',
            unsafe_allow_html=True
        )

        metrics = [

            ("👥 Total Patients",
             "SELECT COUNT(*) FROM patients"),

            ("👨‍⚕️ Total Doctors",
             "SELECT COUNT(*) FROM doctors"),

            ("📅 Appointments",
             "SELECT COUNT(*) FROM appointments"),

            ("💰 Total Bills",
             "SELECT COUNT(*) FROM bills"),

            ("⏳ Pending Admissions", """
                SELECT COUNT(*)
                FROM admission_requests
                WHERE status='Pending'
            """)
        ]

        show_metrics(conn, metrics)

        rows = conn.execute("""
            SELECT
                a.id,
                p.full_name AS patient,
                d.full_name AS doctor,
                a.appointment_date,
                a.appointment_time,
                a.status

            FROM appointments a

            JOIN patients p
                ON p.id = a.patient_id

            JOIN doctors d
                ON d.id = a.doctor_id

            ORDER BY a.id DESC
            LIMIT 10
        """).fetchall()

    # PATIENT DASHBOARD
    # ======================================

    elif role == "Patient":

        patient = conn.execute("""
            SELECT id, full_name
            FROM patients
            WHERE user_id=?
        """, (user_id,)).fetchone()

        if not patient:

            st.warning(
                "Your account is not linked to a patient record. "
                "Please contact Admin."
            )
            return

        patient_id = patient["id"]

        st.markdown(
            '<div class="section-heading">❤️ My Health Overview</div>',
            unsafe_allow_html=True
        )

        metrics = [

            ("📅 My Appointments", """
                SELECT COUNT(*)
                FROM appointments
                WHERE patient_id=?
            """),

            ("📋 My Medical Records", """
                SELECT COUNT(*)
                FROM medical_records
                WHERE patient_id=?
            """),

            ("💊 My Prescriptions", """
                SELECT COUNT(*)
                FROM prescriptions
                WHERE patient_id=?
            """),

            ("💰 My Bills", """
                SELECT COUNT(*)
                FROM bills
                WHERE patient_id=?
            """),

            ("🏥 My Admission Requests", """
                SELECT COUNT(*)
                FROM admission_requests
                WHERE patient_id=?
            """)
        ]

        show_metrics(conn, metrics, (patient_id,))

        rows = conn.execute("""
            SELECT
                a.id,
                d.full_name AS doctor,
                a.appointment_date,
                a.appointment_time,
                a.status

            FROM appointments a

            JOIN doctors d
                ON d.id = a.doctor_id

            WHERE a.patient_id=?

            ORDER BY a.id DESC
            LIMIT 10
        """, (patient_id,)).fetchall()

    else:

        st.error("Invalid user role.")
        return

    # RECENT APPOINTMENTS
    # ======================================

    show_recent_appointments(rows)

    # FOOTER
    # ======================================

    st.markdown("---")

    st.caption(
        "🏥 Hospital Management System | "
        "Academic Demonstration Prototype | "
        "Use fictional data only."
    )