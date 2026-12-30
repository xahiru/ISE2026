import html
import re
import streamlit as st


# Only these two contacts are visible to non-admin users.
LIMITED_VIEW_CONTACTS = ("Ambulance", "Admin Contact Number")


def _clean_tel(number):
    """Return a safe tel: value containing digits and an optional leading +."""
    raw = str(number or "").strip()
    digits = re.sub(r"\D", "", raw)
    if not digits:
        return ""
    return ("+" if raw.startswith("+") else "") + digits


def _valid_phone(number):
    raw = str(number or "").strip()
    if not raw:
        return True
    if not re.fullmatch(r"[0-9+\-()\s]{3,25}", raw):
        return False
    return len(re.sub(r"\D", "", raw)) >= 3


def _show_call_card(service_name, phone_number, description=""):
    safe_name = html.escape(str(service_name))
    safe_phone = html.escape(str(phone_number or "Not configured"))
    safe_description = html.escape(str(description or ""))
    tel_number = _clean_tel(phone_number)

    st.markdown(
        f"""
        <div style="
            background:white;
            border:1px solid #e5eaf1;
            border-radius:12px;
            padding:18px;
            margin-bottom:12px;
        ">
            <div style="font-size:18px;font-weight:700;color:#17365d;">
                {safe_name}
            </div>
            <div style="font-size:25px;font-weight:800;margin:8px 0;color:#172b4d;">
                {safe_phone}
            </div>
            <div style="font-size:13px;color:#667085;margin-bottom:12px;">
                {safe_description}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    if tel_number:
        st.markdown(
            f"""
            <a href="tel:{html.escape(tel_number, quote=True)}"
               style="
                   display:inline-block;
                   background:#16834a;
                   color:white;
                   padding:9px 18px;
                   border-radius:8px;
                   text-decoration:none;
                   font-weight:700;
                   margin-top:-5px;
                   margin-bottom:16px;
               ">
               📞 Call {safe_name}
            </a>
            """,
            unsafe_allow_html=True
        )
    else:
        st.info("This number has not been configured by the Admin yet.")


def _admin_panel(conn):
    st.subheader("🇧🇩 Bangladesh Emergency Helplines")
    st.caption(
        "Admin can add, update or delete emergency contact records. "
        "Verify contact details before using them in a real service."
    )

    rows = conn.execute("""
        SELECT id, service_name, phone_number, description, updated_at
        FROM emergency_contacts
        ORDER BY id
    """).fetchall()

    if rows:
        st.dataframe(
            [
                {
                    "Service": row["service_name"],
                    "Phone Number": row["phone_number"] or "Not configured",
                    "Description": row["description"] or ""
                }
                for row in rows
            ],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No emergency contacts have been added.")

    st.markdown("---")
    st.subheader("➕ Add New Contact")

    with st.form("add_emergency_contact_form", clear_on_submit=True):
        new_name = st.text_input("Service name")
        new_phone = st.text_input("Phone number")
        new_description = st.text_area("Description")
        add_clicked = st.form_submit_button(
            "Add Contact",
            use_container_width=True
        )

    if add_clicked:
        if not new_name.strip():
            st.error("Service name is required.")
        elif not _valid_phone(new_phone):
            st.error("Enter a valid phone number (digits, +, spaces, - or brackets).")
        else:
            try:
                conn.execute("""
                    INSERT INTO emergency_contacts
                        (service_name, phone_number, description, updated_at)
                    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                """, (
                    new_name.strip(),
                    new_phone.strip(),
                    new_description.strip()
                ))
                conn.commit()
                st.success("Emergency contact added.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not add contact. The service name may already exist. Details: {exc}")

    st.markdown("---")
    st.subheader("✏️ Edit or Delete Contact")

    rows = conn.execute("""
        SELECT id, service_name, phone_number, description
        FROM emergency_contacts
        ORDER BY id
    """).fetchall()

    if not rows:
        st.info("There are no contacts to edit.")
        return

    row_map = {f"{r['service_name']} — {r['phone_number'] or 'No number'}": r["id"] for r in rows}
    selected_label = st.selectbox("Select a contact", list(row_map))
    selected_id = row_map[selected_label]
    selected = next(r for r in rows if r["id"] == selected_id)

    with st.form("edit_emergency_contact_form"):
        edit_name = st.text_input(
            "Service name",
            value=selected["service_name"]
        )
        edit_phone = st.text_input(
            "Phone number",
            value=selected["phone_number"] or ""
        )
        edit_description = st.text_area(
            "Description",
            value=selected["description"] or ""
        )
        save_clicked = st.form_submit_button(
            "Save Changes",
            use_container_width=True
        )

    if save_clicked:
        if not edit_name.strip():
            st.error("Service name is required.")
        elif not _valid_phone(edit_phone):
            st.error("Enter a valid phone number.")
        else:
            try:
                conn.execute("""
                    UPDATE emergency_contacts
                    SET service_name=?,
                        phone_number=?,
                        description=?,
                        updated_at=CURRENT_TIMESTAMP
                    WHERE id=?
                """, (
                    edit_name.strip(),
                    edit_phone.strip(),
                    edit_description.strip(),
                    selected_id
                ))
                conn.commit()
                st.success("Emergency contact updated.")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not update contact. The service name may already exist. Details: {exc}")

    confirm_delete = st.checkbox(
        f"I confirm that I want to delete: {selected['service_name']}",
        key=f"confirm_delete_emergency_{selected_id}"
    )
    if st.button(
        "🗑️ Delete Selected Contact",
        disabled=not confirm_delete,
        type="secondary",
        use_container_width=True
    ):
        conn.execute(
            "DELETE FROM emergency_contacts WHERE id=?",
            (selected_id,)
        )
        conn.commit()
        st.success("Emergency contact deleted.")
        st.rerun()


def _limited_user_panel(conn, role):
    st.subheader("🚨 Emergency Help — Bangladesh")
    st.warning(
        "For an immediate emergency in Bangladesh, call 999. "
        "This page is an information shortcut, not an emergency-response service."
    )

    placeholders = ",".join("?" for _ in LIMITED_VIEW_CONTACTS)
    rows = conn.execute(
        f"""
        SELECT service_name, phone_number, description
        FROM emergency_contacts
        WHERE service_name IN ({placeholders})
        ORDER BY CASE service_name
            WHEN 'Ambulance' THEN 1
            WHEN 'Admin Contact Number' THEN 2
            ELSE 3
        END
        """,
        LIMITED_VIEW_CONTACTS
    ).fetchall()

    found = {row["service_name"]: row for row in rows}

    for name in LIMITED_VIEW_CONTACTS:
        row = found.get(name)
        if row:
            _show_call_card(
                row["service_name"],
                row["phone_number"],
                row["description"]
            )
        else:
            st.info(f"{name}: Admin has not configured this contact yet.")


def show(conn, user):
    role = str(user.get("role", "")) if hasattr(user, "get") else str(user["role"])

    if role == "Admin":
        _admin_panel(conn)
    elif role in ("Doctor", "Nurse", "Patient", "Receptionist"):
        _limited_user_panel(conn, role)
    else:
        st.error("You do not have permission to view emergency contacts.")
