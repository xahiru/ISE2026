import streamlit as st
import pandas as pd


def show(conn, user):
    st.title("Billing Management")

    role = user["role"]
    user_id = user["id"]

    if role not in ("Admin", "Receptionist", "Patient"):
        st.error("Access denied.")
        return

    # Admin and Receptionist can create bills.
    if role in ("Admin", "Receptionist"):

        patients = conn.execute("""
            SELECT id, full_name
            FROM patients
            ORDER BY full_name
        """).fetchall()

        if patients:
            st.subheader("Create New Bill")

            patient_map = {
                f"{p['full_name']} (ID {p['id']})": p["id"]
                for p in patients
            }

            with st.form("bill_form"):
                selected_patient = st.selectbox(
                    "Select Patient",
                    list(patient_map)
                )

                description = st.text_input("Description")
                amount = st.number_input(
                    "Amount",
                    min_value=0.0,
                    step=10.0
                )

                submitted = st.form_submit_button("Create Bill")

            if submitted:
                if amount <= 0:
                    st.error("Amount must be greater than zero.")
                else:
                    conn.execute("""
                        INSERT INTO bills
                        (patient_id, description, amount)
                        VALUES (?, ?, ?)
                    """, (
                        patient_map[selected_patient],
                        description.strip(),
                        float(amount)
                    ))

                    conn.commit()
                    st.success("Bill created successfully.")
                    st.rerun()

        else:
            st.info("No patient records available.")

    # Patient can only see their own bills.
    if role == "Patient":
        rows = conn.execute("""
            SELECT b.id,
                   p.full_name AS patient,
                   b.description,
                   b.amount,
                   b.status,
                   b.bill_date
            FROM bills b
            JOIN patients p ON p.id=b.patient_id
            WHERE p.user_id=?
            ORDER BY b.id DESC
        """, (user_id,)).fetchall()

    else:
        rows = conn.execute("""
            SELECT b.id,
                   p.full_name AS patient,
                   b.description,
                   b.amount,
                   b.status,
                   b.bill_date
            FROM bills b
            JOIN patients p ON p.id=b.patient_id
            ORDER BY b.id DESC
        """).fetchall()

    st.subheader("Bill Records")

    if rows:
        st.dataframe(
            pd.DataFrame([dict(r) for r in rows]),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No bills found.")

    # Only Admin and Receptionist can update payment status.
    if rows and role in ("Admin", "Receptionist"):

        unpaid = [r for r in rows if r["status"] != "Paid"]

        if unpaid:
            bill_map = {
                f"Bill #{r['id']} — {r['patient']} — {r['amount']}":
                r["id"]
                for r in unpaid
            }

            selected = st.selectbox(
                "Select unpaid bill",
                list(bill_map)
            )

            if st.button("Mark as Paid"):
                conn.execute("""
                    UPDATE bills
                    SET status='Paid'
                    WHERE id=?
                """, (bill_map[selected],))

                conn.commit()
                st.success("Payment status updated.")
                st.rerun()