import streamlit as st
import pandas as pd
from datetime import date, time


def get_accessible_patients(conn, user):

    role = user["role"]
    user_id = user["id"]

    if role in ("Admin", "Receptionist"):
        return conn.execute("""
            SELECT id, full_name
            FROM patients
            ORDER BY full_name
        """).fetchall()

    elif role == "Patient":
        return conn.execute("""
            SELECT id, full_name
            FROM patients
            WHERE user_id = ?
        """, (user_id,)).fetchall()

    elif role == "Doctor":
        return conn.execute("""
            SELECT DISTINCT p.id, p.full_name
            FROM patients p
            JOIN appointments a ON a.patient_id = p.id
            JOIN doctors d ON d.id = a.doctor_id
            WHERE d.user_id = ?
            ORDER BY p.full_name
        """, (user_id,)).fetchall()

    elif role == "Nurse":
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

    st.title("Appointment Management")

    role = user["role"]

    # --------------------------------
    # Booking permission
    # --------------------------------

    if role in ("Admin", "Receptionist"):

        patients = conn.execute("""
            SELECT id, full_name
            FROM patients
            ORDER BY full_name
        """).fetchall()

        doctors = conn.execute("""
            SELECT id, full_name
            FROM doctors
            ORDER BY full_name
        """).fetchall()

        if patients and doctors:

            with st.form("book_appointment"):

                pmap = {
                    f"{r['full_name']} (ID {r['id']})": r["id"]
                    for r in patients
                }

                dmap = {
                    f"{r['full_name']} (ID {r['id']})": r["id"]
                    for r in doctors
                }

                patient = st.selectbox(
                    "Patient",
                    list(pmap)
                )

                doctor = st.selectbox(
                    "Doctor",
                    list(dmap)
                )

                c1, c2 = st.columns(2)

                ap_date = c1.date_input(
                    "Date",
                    min_value=date.today()
                )

                ap_time = c2.time_input(
                    "Time",
                    value=time(9, 0)
                )

                reason = st.text_input("Reason for visit")

                submitted = st.form_submit_button(
                    "Book appointment"
                )

            if submitted:

                conn.execute("""
                    INSERT INTO appointments (
                        patient_id,
                        doctor_id,
                        appointment_date,
                        appointment_time,
                        reason
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    pmap[patient],
                    dmap[doctor],
                    str(ap_date),
                    ap_time.strftime("%H:%M"),
                    reason.strip()
                ))

                conn.commit()

                st.success("Appointment booked.")
                st.rerun()

    # --------------------------------
    # View appointments
    # --------------------------------

    if role == "Admin":
        query = """
            SELECT a.id, p.full_name AS patient,
                   d.full_name AS doctor,
                   a.appointment_date,
                   a.appointment_time,
                   a.reason,
                   a.status
            FROM appointments a
            JOIN patients p ON p.id = a.patient_id
            JOIN doctors d ON d.id = a.doctor_id
            ORDER BY a.appointment_date DESC
        """
        rows = conn.execute(query).fetchall()

    elif role == "Patient":
        rows = conn.execute("""
            SELECT a.id, p.full_name AS patient,
                   d.full_name AS doctor,
                   a.appointment_date,
                   a.appointment_time,
                   a.status
            FROM appointments a
            JOIN patients p ON p.id = a.patient_id
            JOIN doctors d ON d.id = a.doctor_id
            WHERE p.user_id = ?
            ORDER BY a.appointment_date DESC
        """, (user["id"],)).fetchall()

    elif role == "Doctor":
        rows = conn.execute("""
            SELECT a.id, p.full_name AS patient,
                   d.full_name AS doctor,
                   a.appointment_date,
                   a.appointment_time,
                   a.status
            FROM appointments a
            JOIN patients p ON p.id = a.patient_id
            JOIN doctors d ON d.id = a.doctor_id
            WHERE d.user_id = ?
            ORDER BY a.appointment_date DESC
        """, (user["id"],)).fetchall()

    elif role == "Nurse":
        rows = conn.execute("""
            SELECT a.id, p.full_name AS patient,
                   d.full_name AS doctor,
                   a.appointment_date,
                   a.appointment_time,
                   a.status
            FROM appointments a
            JOIN patients p ON p.id = a.patient_id
            JOIN doctors d ON d.id = a.doctor_id
            JOIN nurse_patient_assignments n
                ON n.patient_id = p.id
            WHERE n.nurse_user_id = ?
            ORDER BY a.appointment_date DESC
        """, (user["id"],)).fetchall()

    elif role == "Receptionist":
        rows = conn.execute("""
            SELECT a.id, p.full_name AS patient,
                   d.full_name AS doctor,
                   a.appointment_date,
                   a.appointment_time,
                   a.status
            FROM appointments a
            JOIN patients p ON p.id = a.patient_id
            JOIN doctors d ON d.id = a.doctor_id
            ORDER BY a.appointment_date DESC
        """).fetchall()

    else:
        rows = []

    st.subheader("Appointments")

    if rows:
        st.dataframe(
            pd.DataFrame([dict(r) for r in rows]),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No appointments available.")

    # --------------------------------
    # Update appointment status
    # --------------------------------

    if role in ("Admin", "Receptionist", "Doctor") and rows:

        st.subheader("Update Appointment Status")

        amap = {
            f"Appointment #{r['id']} — {r['patient']}": r["id"]
            for r in rows
        }

        selected = st.selectbox(
            "Choose appointment",
            list(amap)
        )

        status = st.selectbox(
            "New status",
            ["Scheduled", "Completed", "Cancelled"]
        )

        if st.button("Update status"):

            appointment_id = amap[selected]

            if role == "Doctor":
                conn.execute("""
                    UPDATE appointments
                    SET status = ?
                    WHERE id = ?
                    AND doctor_id IN (
                        SELECT id FROM doctors
                        WHERE user_id = ?
                    )
                """, (
                    status,
                    appointment_id,
                    user["id"]
                ))

            else:
                conn.execute("""
                    UPDATE appointments
                    SET status = ?
                    WHERE id = ?
                """, (status, appointment_id))

            conn.commit()

            st.success("Appointment status updated.")
            st.rerun()