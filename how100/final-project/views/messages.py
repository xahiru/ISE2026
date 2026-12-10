import streamlit as st
import pandas as pd


def get_accessible_patient_ids(conn, user):
    role = user["role"]
    user_id = user["id"]

    if role == "Admin":
        rows = conn.execute("""
            SELECT id AS patient_id
            FROM patients
        """).fetchall()

    elif role == "Patient":
        rows = conn.execute("""
            SELECT id AS patient_id
            FROM patients
            WHERE user_id=?
        """, (user_id,)).fetchall()

    elif role == "Doctor":
        rows = conn.execute("""
            SELECT DISTINCT a.patient_id
            FROM appointments a
            JOIN doctors d ON d.id = a.doctor_id
            WHERE d.user_id=?
        """, (user_id,)).fetchall()

    elif role == "Nurse":
        rows = conn.execute("""
            SELECT patient_id
            FROM nurse_patient_assignments
            WHERE nurse_user_id=?
        """, (user_id,)).fetchall()

    else:
        rows = []

    return [r["patient_id"] for r in rows]


def show(conn, user):
    st.title("Messages & Notifications")

    role = user["role"]
    user_id = user["id"]

    if role not in ("Admin", "Doctor", "Nurse", "Patient"):
        st.error("Access denied.")
        return

    accessible_ids = get_accessible_patient_ids(conn, user)

    # -------------------------------------------------
    # RECIPIENT SELECTION
    # -------------------------------------------------

    if role == "Admin":
        contacts = conn.execute("""
            SELECT id, full_name, role
            FROM users
            WHERE id != ?
            ORDER BY role, full_name
        """, (user_id,)).fetchall()

    elif role == "Patient":
        contacts = conn.execute("""
            SELECT id, full_name, role
            FROM users
            WHERE role IN ('Doctor', 'Nurse')
            AND id != ?
            ORDER BY role, full_name
        """, (user_id,)).fetchall()

    else:
        if accessible_ids:
            placeholders = ",".join("?" for _ in accessible_ids)

            contacts = conn.execute(f"""
                SELECT DISTINCT u.id, u.full_name, u.role
                FROM users u
                JOIN patients p ON p.user_id=u.id
                WHERE p.id IN ({placeholders})
                AND u.role='Patient'
                ORDER BY u.full_name
            """, accessible_ids).fetchall()
        else:
            contacts = []

    # -------------------------------------------------
    # PATIENT MAP
    # -------------------------------------------------

    if contacts:

        contact_map = {
            f"{r['full_name']} ({r['role']})": r["id"]
            for r in contacts
        }

        patient_map = {"No related patient": None}

        if role == "Admin":
            patient_rows = conn.execute("""
                SELECT id, full_name
                FROM patients
                ORDER BY full_name
            """).fetchall()

        else:
            if accessible_ids:
                placeholders = ",".join("?" for _ in accessible_ids)

                patient_rows = conn.execute(
                    f"""
                    SELECT id, full_name
                    FROM patients
                    WHERE id IN ({placeholders})
                    ORDER BY full_name
                    """,
                    accessible_ids
                ).fetchall()
            else:
                patient_rows = []

        for p in patient_rows:
            patient_map[
                f"{p['full_name']} (ID {p['id']})"
            ] = p["id"]

        # -------------------------------------------------
        # SEND MESSAGE
        # -------------------------------------------------

        st.subheader("Send a message")

        with st.form("send_message"):

            recipient = st.selectbox(
                "Send to",
                list(contact_map)
            )

            related_patient = st.selectbox(
                "Related patient",
                list(patient_map)
            )

            body = st.text_area("Message")

            submitted = st.form_submit_button("Send message")

        if submitted:

            if not body.strip():
                st.error("Please write a message.")

            else:
                recipient_id = contact_map[recipient]
                patient_id = patient_map[related_patient]

                conn.execute("""
                    INSERT INTO messages (
                        sender_user_id,
                        recipient_user_id,
                        patient_id,
                        message
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    user_id,
                    recipient_id,
                    patient_id,
                    body.strip()
                ))

                conn.commit()

                st.success("Message sent successfully.")
                st.rerun()

    else:
        st.info("No eligible recipients are available.")

    # -------------------------------------------------
    # INBOX
    # -------------------------------------------------

    unread = conn.execute("""
        SELECT COUNT(*)
        FROM messages
        WHERE recipient_user_id=? AND is_read=0
    """, (user_id,)).fetchone()[0]

    st.metric("Unread messages", unread)

    inbox = conn.execute("""
        SELECT
            m.id,
            u.full_name AS sender,
            u.role AS sender_role,
            m.message,
            m.created_at,
            m.is_read
        FROM messages m
        JOIN users u ON u.id=m.sender_user_id
        WHERE m.recipient_user_id=?
        ORDER BY m.id DESC
    """, (user_id,)).fetchall()

    st.subheader("Inbox")

    if inbox:

        st.dataframe(
            pd.DataFrame([dict(r) for r in inbox]),
            use_container_width=True,
            hide_index=True
        )

        unread_rows = [
            r for r in inbox
            if not r["is_read"]
        ]

        if unread_rows:

            message_map = {
                f"Message #{r['id']} from {r['sender']}": r["id"]
                for r in unread_rows
            }

            selected = st.selectbox(
                "Select unread message",
                list(message_map)
            )

            if st.button("Mark as read"):

                conn.execute("""
                    UPDATE messages
                    SET is_read=1
                    WHERE id=? AND recipient_user_id=?
                """, (
                    message_map[selected],
                    user_id
                ))

                conn.commit()
                st.rerun()

    else:
        st.info("Your inbox is empty.")

    # -------------------------------------------------
    # SENT MESSAGES
    # -------------------------------------------------

    sent = conn.execute("""
        SELECT
            m.id,
            u.full_name AS recipient,
            m.message,
            m.created_at
        FROM messages m
        JOIN users u ON u.id=m.recipient_user_id
        WHERE m.sender_user_id=?
        ORDER BY m.id DESC
    """, (user_id,)).fetchall()

    st.subheader("Sent Messages")

    if sent:

        st.dataframe(
            pd.DataFrame([dict(r) for r in sent]),
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("You have not sent any messages.")
