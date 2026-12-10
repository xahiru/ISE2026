import streamlit as st
from database import hash_password


def show(conn, user):

    if user.get("role") != "Admin":
        st.error("Access denied. Admin only.")
        return

    st.title("Patient Registration Requests")

    # Get all registration requests
    requests = conn.execute("""
        SELECT
            r.*,
            d.full_name AS doctor_name
        FROM registration_requests r
        LEFT JOIN doctors d ON r.doctor_id = d.id
        ORDER BY r.created_at DESC, r.id DESC
    """).fetchall()

    pending = [
        r for r in requests
        if r["status"] == "Pending"
    ]

    approved = [
        r for r in requests
        if r["status"] == "Approved"
    ]

    rejected = [
        r for r in requests
        if r["status"] == "Rejected"
    ]

    # Dashboard metrics
    col1, col2, col3 = st.columns(3)

    col1.metric("Pending Requests", len(pending))
    col2.metric("Approved Requests", len(approved))
    col3.metric("Rejected Requests", len(rejected))

    st.markdown("---")

    if not requests:
        st.info("No registration requests found.")
        return

    # Select request
    request_options = {
        f"Request #{r['id']} - {r['full_name']} ({r['status']})": r["id"]
        for r in requests
    }

    selected_label = st.selectbox(
        "Select Registration Request",
        list(request_options.keys())
    )

    selected_id = request_options[selected_label]

    request = conn.execute("""
        SELECT
            r.*,
            d.full_name AS doctor_name
        FROM registration_requests r
        LEFT JOIN doctors d ON r.doctor_id = d.id
        WHERE r.id = ?
    """, (selected_id,)).fetchone()

    if not request:
        st.error("Registration request not found.")
        return

    st.markdown("### Patient Information")

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Full Name:**", request["full_name"])
        st.write("**Age:**", request["age"])
        st.write("**Gender:**", request["gender"])
        st.write("**Phone:**", request["phone"])

    with col2:
        st.write("**Address:**", request["address"])
        st.write(
            "**Requested Doctor:**",
            request["doctor_name"] or "Not available"
        )
        st.write("**Visit Date:**", request["visit_date"])
        st.write("**Visit Time:**", request["visit_time"])

    st.write("**Reason for Visit:**", request["reason"])
    st.write("**Status:**", request["status"])

    st.markdown("---")

    if request["status"] != "Pending":
        st.info("This request has already been reviewed.")
        return

    requested_username = request["requested_username"]
    requested_password_hash = request["requested_password_hash"]

    # Legacy request check
    if not requested_username or not requested_password_hash:

        st.warning(
            "Legacy Request: This request was submitted before "
            "the new self-registration system. It does not contain "
            "patient-created login credentials."
        )

        st.error(
            "This request cannot be approved through the new "
            "registration flow."
        )

        if st.button("Reject Legacy Request", type="secondary"):

            conn.execute("""
                UPDATE registration_requests
                SET status = 'Rejected',
                    reviewed_at = CURRENT_TIMESTAMP
                WHERE id = ? AND status = 'Pending'
            """, (selected_id,))

            conn.commit()

            st.success("Legacy request rejected.")
            st.rerun()

        return

    st.markdown("### Patient Account Information")

    st.write("**Requested Username:**", requested_username)

    st.caption(
        "The patient's password is securely stored as a hash. "
        "It is not visible to the Admin."
    )

    # Approve request
    st.markdown("### Review Request")

    if st.button(
        "Approve Registration",
        type="primary",
        use_container_width=True
    ):

        try:

            # Check username availability
            existing_user = conn.execute("""
                SELECT id
                FROM users
                WHERE username = ?
            """, (requested_username,)).fetchone()

            if existing_user:
                st.error(
                    "This username already exists. "
                    "The request cannot be approved."
                )
                return

            # Create patient user account
            cursor = conn.execute("""
                INSERT INTO users (
                    username,
                    password_hash,
                    role,
                    full_name
                )
                VALUES (?, ?, 'Patient', ?)
            """, (
                requested_username,
                requested_password_hash,
                request["full_name"]
            ))

            user_id = cursor.lastrowid

            # Create patient profile
            cursor = conn.execute("""
                INSERT INTO patients (
                    full_name,
                    age,
                    gender,
                    phone,
                    address,
                    user_id
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                request["full_name"],
                request["age"],
                request["gender"],
                request["phone"],
                request["address"],
                user_id
            ))

            patient_id = cursor.lastrowid

            # Create appointment
            cursor = conn.execute("""
                INSERT INTO appointments (
                    patient_id,
                    doctor_id,
                    appointment_date,
                    appointment_time,
                    reason,
                    status
                )
                VALUES (?, ?, ?, ?, ?, 'Scheduled')
            """, (
                patient_id,
                request["doctor_id"],
                request["visit_date"],
                request["visit_time"],
                request["reason"]
            ))

            appointment_id = cursor.lastrowid

            # Update registration request
            conn.execute("""
                UPDATE registration_requests
                SET status = 'Approved',
                    patient_id = ?,
                    appointment_id = ?,
                    reviewed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                patient_id,
                appointment_id,
                selected_id
            ))

            conn.commit()

            st.success(
                "Registration approved successfully! "
                "The patient can now log in using their own username "
                "and password."
            )

            st.rerun()

        except Exception as e:

            conn.rollback()

            st.error(
                f"Registration approval failed: {e}"
            )

    # Reject request
    if st.button(
        "Reject Registration",
        type="secondary",
        use_container_width=True
    ):

        conn.execute("""
            UPDATE registration_requests
            SET status = 'Rejected',
                reviewed_at = CURRENT_TIMESTAMP
            WHERE id = ? AND status = 'Pending'
        """, (selected_id,))

        conn.commit()

        st.warning("Registration request rejected.")
        st.rerun()