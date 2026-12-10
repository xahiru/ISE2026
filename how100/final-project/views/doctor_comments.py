import streamlit as st
import pandas as pd


def show(conn, user):
    st.title("Doctor Comments – Patient File")

    role = user["role"]
    user_id = user["id"]

    if role not in ("Admin", "Doctor", "Patient", "Nurse"):
        st.error("Access denied.")
        return

    # Get accessible patients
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

    if not patients:
        st.info("No accessible patient records found.")
        return

    patient_map = {
        f"{p['full_name']} (ID {p['id']})": p["id"]
        for p in patients
    }

    # Doctor can create comments
    if role == "Doctor":

        st.subheader("Add Clinical Comment")

        with st.form("doctor_comment_form"):

            selected_patient = st.selectbox(
                "Select Patient",
                list(patient_map)
            )

            comment = st.text_area("Clinical Comment")

            submitted = st.form_submit_button(
                "Save Comment"
            )

        if submitted:
            if not comment.strip():
                st.error("Please enter a comment.")

            else:
                conn.execute("""
                    INSERT INTO doctor_comments
                    (
                        patient_id,
                        doctor_user_id,
                        doctor_name,
                        comment
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    patient_map[selected_patient],
                    user_id,
                    user["full_name"],
                    comment.strip()
                ))

                conn.commit()
                st.success("Comment saved successfully.")
                st.rerun()

    # View comments
    st.subheader("Patient Clinical Comments")

    selected = st.selectbox(
        "Select Patient",
        list(patient_map)
    )

    patient_id = patient_map[selected]

    rows = conn.execute("""
        SELECT doctor_name,
               comment,
               created_at
        FROM doctor_comments
        WHERE patient_id=?
        ORDER BY id DESC
    """, (patient_id,)).fetchall()

    if rows:
        st.dataframe(
            pd.DataFrame([dict(r) for r in rows]),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No doctor comments found for this patient.")