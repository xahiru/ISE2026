import streamlit as st
import pandas as pd


def get_patient_access(conn, user):
    """Return only patients the logged-in user is allowed to access."""

    role = user["role"]
    user_id = user["id"]

    if role in ("Admin", "Receptionist"):
        return conn.execute("""
            SELECT * FROM patients
            ORDER BY id DESC
        """).fetchall()

    elif role == "Patient":
        return conn.execute("""
            SELECT * FROM patients
            WHERE user_id = ?
            ORDER BY id DESC
        """, (user_id,)).fetchall()

    elif role == "Doctor":
        return conn.execute("""
            SELECT DISTINCT p.*
            FROM patients p
            JOIN appointments a ON p.id = a.patient_id
            JOIN doctors d ON a.doctor_id = d.id
            WHERE d.user_id = ?
            ORDER BY p.id DESC
        """, (user_id,)).fetchall()

    elif role == "Nurse":
        return conn.execute("""
            SELECT DISTINCT p.*
            FROM patients p
            JOIN nurse_patient_assignments n
                ON p.id = n.patient_id
            WHERE n.nurse_user_id = ?
            ORDER BY p.id DESC
        """, (user_id,)).fetchall()

    return []


def show(conn, user):
    st.title("Patient Management")

    role = user["role"]

    # --------------------------------
    # Register Patient
    # --------------------------------

    if role in ("Admin", "Receptionist"):

        with st.form("add_patient"):
            st.subheader("Register Patient")

            name = st.text_input("Full name")

            c1, c2 = st.columns(2)

            age = c1.number_input(
                "Age",
                min_value=0,
                max_value=120,
                value=0
            )

            gender = c2.selectbox(
                "Gender",
                ["Not specified", "Female", "Male", "Other"]
            )

            phone = st.text_input("Phone")
            address = st.text_area("Address")

            submitted = st.form_submit_button("Save patient")

        if submitted:
            if not name.strip():
                st.error("Please enter the patient's name.")

            else:
                try:
                    conn.execute("""
                        INSERT INTO patients (
                            full_name, age, gender, phone, address
                        )
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        name.strip(),
                        int(age),
                        gender,
                        phone.strip(),
                        address.strip()
                    ))

                    conn.commit()
                    st.success("Patient registered successfully.")
                    st.rerun()

                except Exception:
                    conn.rollback()
                    st.error("Could not register patient.")

    # --------------------------------
    # Patient List
    # --------------------------------

    st.subheader("Patient List")

    rows = get_patient_access(conn, user)

    if not rows:
        st.info("No patient records available for your account.")
        return

    # Receptionist must not see sensitive clinical information.
    if role == "Receptionist":
        display_rows = [
            {
                "ID": r["id"],
                "Full Name": r["full_name"],
                "Age": r["age"],
                "Gender": r["gender"],
                "Phone": r["phone"],
                "Address": r["address"]
            }
            for r in rows
        ]

    else:
        display_rows = [
            dict(r) for r in rows
        ]

    st.dataframe(
        pd.DataFrame(display_rows),
        use_container_width=True,
        hide_index=True
    )

    # --------------------------------
    # Delete Patient
    # --------------------------------

    if role == "Admin":

        st.subheader("Delete Patient")

        patient_ids = [r["id"] for r in rows]

        selected_id = st.selectbox(
            "Select patient ID",
            patient_ids
        )

        if st.button("Delete selected patient"):

            try:
                conn.execute(
                    "DELETE FROM patients WHERE id = ?",
                    (selected_id,)
                )

                conn.commit()

                st.success("Patient deleted successfully.")
                st.rerun()

            except Exception:
                conn.rollback()

                st.error(
                    "Cannot delete this patient because linked records exist."
                )