import streamlit as st
import pandas as pd
from database import hash_password


def show(conn, user):
    st.title("Doctor Management")

    role = user["role"]
    user_id = user["id"]

    if role not in ("Admin", "Receptionist", "Doctor"):
        st.error("Access denied.")
        return

    # Admin can add a doctor and create a login account.
    if role == "Admin":

        st.subheader("Register New Doctor")

        with st.form("add_doctor"):

            name = st.text_input("Doctor Full Name")
            specialty = st.text_input("Specialization")
            phone = st.text_input("Phone")
            email = st.text_input("Email")

            st.write("Doctor Login Account")

            username = st.text_input("Username")
            password = st.text_input(
                "Temporary Password",
                type="password"
            )

            confirm = st.text_input(
                "Confirm Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Create Doctor Account",
                type="primary"
            )

        if submitted:

            if not name.strip() or not username.strip():
                st.error("Doctor name and username are required.")

            elif len(password) < 8:
                st.error("Password must contain at least 8 characters.")

            elif password != confirm:
                st.error("Passwords do not match.")

            else:
                try:
                    existing = conn.execute("""
                        SELECT id FROM users
                        WHERE username=?
                    """, (username.strip(),)).fetchone()

                    if existing:
                        st.error("Username already exists.")

                    else:
                        cur = conn.execute("""
                            INSERT INTO users
                            (username, password_hash, role, full_name)
                            VALUES (?, ?, 'Doctor', ?)
                        """, (
                            username.strip(),
                            hash_password(password),
                            name.strip()
                        ))

                        doctor_user_id = cur.lastrowid

                        conn.execute("""
                            INSERT INTO doctors
                            (
                                full_name,
                                specialization,
                                phone,
                                email,
                                user_id
                            )
                            VALUES (?, ?, ?, ?, ?)
                        """, (
                            name.strip(),
                            specialty.strip(),
                            phone.strip(),
                            email.strip(),
                            doctor_user_id
                        ))

                        conn.commit()

                        st.success(
                            "Doctor profile and login account created."
                        )
                        st.rerun()

                except Exception as exc:
                    conn.rollback()
                    st.error(f"Could not create doctor: {exc}")

    # Receptionist can only view operational doctor details.
    if role == "Receptionist":

        rows = conn.execute("""
            SELECT id,
                   full_name,
                   specialization,
                   phone,
                   email
            FROM doctors
            ORDER BY full_name
        """).fetchall()

    # Doctor can only see their own profile.
    elif role == "Doctor":

        rows = conn.execute("""
            SELECT id,
                   full_name,
                   specialization,
                   phone,
                   email
            FROM doctors
            WHERE user_id=?
        """, (user_id,)).fetchall()

    else:
        rows = conn.execute("""
            SELECT id,
                   full_name,
                   specialization,
                   phone,
                   email
            FROM doctors
            ORDER BY id DESC
        """).fetchall()

    st.subheader("Doctor Records")

    if rows:
        st.dataframe(
            pd.DataFrame([dict(r) for r in rows]),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No doctor records found.")