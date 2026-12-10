import streamlit as st
import pandas as pd


BUILDINGS = [
    "Main Building",
    "Emergency Building",
    "Outpatient Building",
    "Maternity Building"
]


def show(conn, user):
    st.title("Patient Admission Requests")

    role = user["role"]
    user_id = user["id"]

    if role not in ("Admin", "Doctor", "Nurse", "Patient"):
        st.error("Access denied.")
        return

    # Find accessible patients
    if role == "Admin":
        patients = conn.execute("""
            SELECT id, full_name
            FROM patients
            ORDER BY full_name
        """).fetchall()

    elif role == "Patient":
        patients = conn.execute("""
            SELECT id, full_name
            FROM patients
            WHERE user_id=?
        """, (user_id,)).fetchall()

    elif role == "Doctor":
        patients = conn.execute("""
            SELECT DISTINCT p.id, p.full_name
            FROM patients p
            JOIN appointments a ON a.patient_id=p.id
            JOIN doctors d ON d.id=a.doctor_id
            WHERE d.user_id=?
            ORDER BY p.full_name
        """, (user_id,)).fetchall()

    else:
        patients = conn.execute("""
            SELECT p.id, p.full_name
            FROM patients p
            JOIN nurse_patient_assignments n
                ON n.patient_id=p.id
            WHERE n.nurse_user_id=?
            ORDER BY p.full_name
        """, (user_id,)).fetchall()

    patient_ids = [p["id"] for p in patients]

    # Patient admission request
    if role == "Patient":

        if not patients:
            st.warning(
                "Your patient account is not linked to a patient record. "
                "Please contact the hospital Admin."
            )
            return

        patient = patients[0]

        st.subheader("Request Hospital Admission")

        with st.form("admission_request"):

            st.write(f"Patient: **{patient['full_name']}**")

            building = st.selectbox(
                "Requested Building",
                BUILDINGS
            )

            ward = st.text_input("Preferred Ward")
            room = st.text_input("Preferred Room")
            reason = st.text_area("Reason for Admission")

            submitted = st.form_submit_button(
                "Send Admission Request"
            )

        if submitted:
            if not ward.strip() or not room.strip():
                st.error("Ward and room preferences are required.")

            else:
                conn.execute("""
                    INSERT INTO admission_requests
                    (
                        patient_id,
                        requested_building,
                        requested_ward,
                        requested_room,
                        reason
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    patient["id"],
                    building,
                    ward.strip(),
                    room.strip(),
                    reason.strip()
                ))

                conn.commit()
                st.success("Admission request sent to Admin.")
                st.rerun()

    # Read requests
    st.subheader("Admission Requests and Status")

    if not patient_ids:
        st.info("No assigned patient records are available.")
        return

    placeholders = ",".join("?" for _ in patient_ids)

    rows = conn.execute(f"""
        SELECT a.*,
               p.full_name AS patient_name
        FROM admission_requests a
        JOIN patients p ON p.id=a.patient_id
        WHERE a.patient_id IN ({placeholders})
        ORDER BY a.id DESC
    """, patient_ids).fetchall()

    if rows:
        st.dataframe(
            pd.DataFrame([dict(r) for r in rows]),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No admission requests found.")

    # Admin review
    if role == "Admin":

        pending = [
            r for r in rows
            if r["status"] == "Pending"
        ]

        if pending:
            st.subheader("Review Admission Request")

            request_map = {
                f"Request #{r['id']} — {r['patient_name']}": r
                for r in pending
            }

            selected = st.selectbox(
                "Select Pending Request",
                list(request_map)
            )

            request = request_map[selected]

            st.write(
                "Requested:",
                request["requested_building"],
                "/",
                request["requested_ward"],
                "/",
                request["requested_room"]
            )

            building = st.selectbox(
                "Approved Building",
                BUILDINGS
            )

            ward = st.text_input(
                "Approved Ward",
                value=request["requested_ward"]
            )

            room = st.text_input(
                "Approved Room",
                value=request["requested_room"]
            )

            note = st.text_area("Admin Note")

            col1, col2 = st.columns(2)

            if col1.button(
                "Approve Admission",
                type="primary"
            ):
                if not ward.strip() or not room.strip():
                    st.error("Ward and room are required.")

                else:
                    conn.execute("""
                        UPDATE admission_requests
                        SET status='Approved',
                            approved_building=?,
                            approved_ward=?,
                            approved_room=?,
                            admin_note=?,
                            reviewed_at=CURRENT_TIMESTAMP
                        WHERE id=? AND status='Pending'
                    """, (
                        building,
                        ward.strip(),
                        room.strip(),
                        note.strip(),
                        request["id"]
                    ))

                    conn.commit()
                    st.success("Admission approved.")
                    st.rerun()

            if col2.button("Reject Request"):
                conn.execute("""
                    UPDATE admission_requests
                    SET status='Rejected',
                        admin_note=?,
                        reviewed_at=CURRENT_TIMESTAMP
                    WHERE id=? AND status='Pending'
                """, (
                    note.strip(),
                    request["id"]
                ))

                conn.commit()
                st.warning("Admission request rejected.")
                st.rerun()