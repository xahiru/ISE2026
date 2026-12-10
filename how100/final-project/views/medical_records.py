import streamlit as st
import pandas as pd
from datetime import date


def get_accessible_patients(conn, user):

    role = user["role"]
    user_id = user["id"]

    if role == "Admin":
        return conn.execute("""
            SELECT id, full_name
            FROM patients
            ORDER BY full_name
        """).fetchall()

    if role == "Patient":
        return conn.execute("""
            SELECT id, full_name
            FROM patients
            WHERE user_id = ?
        """, (user_id,)).fetchall()

    if role == "Doctor":
        return conn.execute("""
            SELECT DISTINCT p.id, p.full_name
            FROM patients p
            JOIN appointments a ON a.patient_id = p.id
            JOIN doctors d ON d.id = a.doctor_id
            WHERE d.user_id = ?
            ORDER BY p.full_name
        """, (user_id,)).fetchall()

    if role == "Nurse":
        return conn.execute("""
            SELECT p.id, p.full_name
            FROM patients p
            JOIN nurse_patient_assignments n
                ON n.patient_id = p.id
            WHERE n.nurse_user_id = ?
            ORDER BY p.full_name
        """, (user_id,)).fetchall()

    return []


def show(conn, user):

    st.title("Medical Records")

    role = user["role"]

    patients = get_accessible_patients(conn, user)

    if not patients:
        st.info("No assigned patient records available.")
        return

    # Only Admin and Doctor can create clinical records.
    if role in ("Admin", "Doctor"):

        with st.form("medical_record"):

            pmap = {
                f"{r['full_name']} (ID {r['id']})": r["id"]
                for r in patients
            }

            patient = st.selectbox(
                "Patient",
                list(pmap)
            )

            visit_date = st.date_input(
                "Visit date",
                value=date.today()
            )

            diagnosis = st.text_input("Diagnosis")
            notes = st.text_area("Clinical notes")

            submitted = st.form_submit_button(
                "Save medical record"
            )

        if submitted:

            patient_id = pmap[patient]

            if role == "Doctor":
                doctor_row = conn.execute("""
                    SELECT id
                    FROM doctors
                    WHERE user_id = ?
                """, (user["id"],)).fetchone()

                if not doctor_row:
                    st.error("Doctor account is not linked.")
                    return

                doctor_id = doctor_row["id"]

                assigned = conn.execute("""
                    SELECT 1
                    FROM appointments
                    WHERE patient_id = ?
                    AND doctor_id = ?
                    LIMIT 1
                """, (patient_id, doctor_id)).fetchone()

                if not assigned:
                    st.error("You are not assigned to this patient.")
                    return

            else:
                doctor_id = None

            conn.execute("""
                INSERT INTO medical_records (
                    patient_id,
                    doctor_id,
                    visit_date,
                    diagnosis,
                    notes
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                patient_id,
                doctor_id,
                str(visit_date),
                diagnosis.strip(),
                notes.strip()
            ))

            conn.commit()

            st.success("Medical record saved.")
            st.rerun()

    # --------------------------------
    # Display records
    # --------------------------------

    if role == "Admin":

        rows = conn.execute("""
            SELECT m.id, p.full_name AS patient,
                   COALESCE(d.full_name, '—') AS doctor,
                   m.visit_date, m.diagnosis, m.notes
            FROM medical_records m
            JOIN patients p ON p.id = m.patient_id
            LEFT JOIN doctors d ON d.id = m.doctor_id
            ORDER BY m.id DESC
        """).fetchall()

    elif role == "Patient":

        rows = conn.execute("""
            SELECT m.id, p.full_name AS patient,
                   COALESCE(d.full_name, '—') AS doctor,
                   m.visit_date, m.diagnosis, m.notes
            FROM medical_records m
            JOIN patients p ON p.id = m.patient_id
            LEFT JOIN doctors d ON d.id = m.doctor_id
            WHERE p.user_id = ?
            ORDER BY m.id DESC
        """, (user["id"],)).fetchall()

    elif role == "Doctor":

        rows = conn.execute("""
            SELECT m.id, p.full_name AS patient,
                   COALESCE(d.full_name, '—') AS doctor,
                   m.visit_date, m.diagnosis, m.notes
            FROM medical_records m
            JOIN patients p ON p.id = m.patient_id
            JOIN doctors d ON d.id = m.doctor_id
            WHERE d.user_id = ?
            ORDER BY m.id DESC
        """, (user["id"],)).fetchall()

    elif role == "Nurse":

        rows = conn.execute("""
            SELECT m.id, p.full_name AS patient,
                   m.visit_date, m.diagnosis, m.notes
            FROM medical_records m
            JOIN patients p ON p.id = m.patient_id
            JOIN nurse_patient_assignments n
                ON n.patient_id = p.id
            WHERE n.nurse_user_id = ?
            ORDER BY m.id DESC
        """, (user["id"],)).fetchall()

    else:
        rows = []

    st.subheader("Medical History")

    if rows:
        st.dataframe(
            pd.DataFrame([dict(r) for r in rows]),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No medical records available.")