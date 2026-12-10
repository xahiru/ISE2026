import streamlit as st
import pandas as pd


def show(conn, user):
    st.title("Prescription Management")

    role = user["role"]
    user_id = user["id"]

    if role not in ("Admin", "Doctor", "Nurse", "Patient"):
        st.error("Access denied.")
        return

    if role == "Admin":
        patients = conn.execute("""
            SELECT id, full_name
            FROM patients
            ORDER BY full_name
        """).fetchall()

    elif role == "Doctor":
        patients = conn.execute("""
            SELECT DISTINCT p.id, p.full_name
            FROM patients p
            JOIN appointments a ON a.patient_id=p.id
            JOIN doctors d ON d.id=a.doctor_id
            WHERE d.user_id=?
            ORDER BY p.full_name
        """, (user_id,)).fetchall()

    elif role == "Nurse":
        patients = conn.execute("""
            SELECT p.id, p.full_name
            FROM patients p
            JOIN nurse_patient_assignments n
                ON n.patient_id=p.id
            WHERE n.nurse_user_id=?
            ORDER BY p.full_name
        """, (user_id,)).fetchall()

    else:
        patients = conn.execute("""
            SELECT id, full_name
            FROM patients
            WHERE user_id=?
        """, (user_id,)).fetchall()

    patient_ids = [p["id"] for p in patients]

    # Create prescription
    if role in ("Admin", "Doctor") and patients:

        st.subheader("Create Prescription")

        with st.form("prescription_form"):

            patient_map = {
                f"{p['full_name']} (ID {p['id']})": p["id"]
                for p in patients
            }

            selected_patient = st.selectbox(
                "Select Patient",
                list(patient_map)
            )

            medicine = st.text_input("Medicine")
            dosage = st.text_input("Dosage")
            instructions = st.text_area("Instructions")

            submitted = st.form_submit_button(
                "Save Prescription"
            )

        if submitted:
            if not medicine.strip():
                st.error("Medicine name is required.")

            else:
                patient_id = patient_map[selected_patient]

                if role == "Doctor":
                    doctor = conn.execute("""
                        SELECT id
                        FROM doctors
                        WHERE user_id=?
                    """, (user_id,)).fetchone()

                    if not doctor:
                        st.error("Your doctor profile is not linked.")
                        return

                    doctor_id = doctor["id"]

                else:
                    doctor_id = None

                conn.execute("""
                    INSERT INTO prescriptions
                    (patient_id, doctor_id, medicine, dosage, instructions)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    patient_id,
                    doctor_id,
                    medicine.strip(),
                    dosage.strip(),
                    instructions.strip()
                ))

                conn.commit()
                st.success("Prescription saved successfully.")
                st.rerun()

    elif role in ("Admin", "Doctor"):
        st.info("No eligible patient records found.")

    # Display prescriptions
    st.subheader("Prescription Records")

    if not patient_ids:
        st.info("No prescription records are available.")
        return

    placeholders = ",".join("?" for _ in patient_ids)

    rows = conn.execute(f"""
        SELECT x.id,
               p.full_name AS patient,
               COALESCE(d.full_name, '—') AS doctor,
               x.medicine,
               x.dosage,
               x.instructions,
               x.prescription_date
        FROM prescriptions x
        JOIN patients p ON p.id=x.patient_id
        LEFT JOIN doctors d ON d.id=x.doctor_id
        WHERE x.patient_id IN ({placeholders})
        ORDER BY x.id DESC
    """, patient_ids).fetchall()

    if rows:
        st.dataframe(
            pd.DataFrame([dict(r) for r in rows]),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No prescriptions found.")