import hashlib
import secrets
from datetime import datetime, timedelta

import streamlit as st
from database import get_connection, hash_password


def login(username, password):
    conn = get_connection()
    try:
        row = conn.execute("""
            SELECT id, username, role, full_name
            FROM users
            WHERE username = ? AND password_hash = ?
        """, (username.strip(), hash_password(password))).fetchone()

        return dict(row) if row else None

    finally:
        conn.close()


def _otp_digest(otp: str) -> str:
    return hashlib.sha256(otp.encode("utf-8")).hexdigest()


def _request_demo_otp(phone: str):
    conn = get_connection()

    try:
        matches = conn.execute("""
            SELECT u.id, u.username
            FROM users u
            JOIN patients p ON p.user_id = u.id
            WHERE u.role = 'Patient' AND p.phone = ?
        """, (phone.strip(),)).fetchall()

        if len(matches) != 1:
            return None, (
                "If this phone number belongs to one patient account, "
                "an OTP can be issued."
            )

        user_id = matches[0]["id"]
        now = datetime.utcnow()

        previous = conn.execute("""
            SELECT requested_at
            FROM password_reset_otps
            WHERE user_id = ?
        """, (user_id,)).fetchone()

        if previous:
            try:
                last_request = datetime.fromisoformat(
                    previous["requested_at"]
                )

                if now - last_request < timedelta(seconds=60):
                    return None, (
                        "Please wait 60 seconds before requesting another OTP."
                    )

            except ValueError:
                pass

        otp = f"{secrets.randbelow(1_000_000):06d}"

        expires = (
            now + timedelta(minutes=5)
        ).isoformat(timespec="seconds")

        conn.execute("""
            INSERT INTO password_reset_otps
                (user_id, otp_hash, expires_at, attempts, requested_at)
            VALUES (?, ?, ?, 0, ?)

            ON CONFLICT(user_id) DO UPDATE SET
                otp_hash = excluded.otp_hash,
                expires_at = excluded.expires_at,
                attempts = 0,
                requested_at = excluded.requested_at
        """, (
            user_id,
            _otp_digest(otp),
            expires,
            now.isoformat(timespec="seconds")
        ))

        conn.commit()

        return otp, "Demo OTP created."

    finally:
        conn.close()


def _reset_with_otp(phone: str, otp: str, new_password: str):
    conn = get_connection()

    try:
        matches = conn.execute("""
            SELECT u.id
            FROM users u
            JOIN patients p ON p.user_id = u.id
            WHERE u.role = 'Patient' AND p.phone = ?
        """, (phone.strip(),)).fetchall()

        if len(matches) != 1:
            return False, "Phone number or OTP is invalid."

        user_id = matches[0]["id"]

        row = conn.execute("""
            SELECT otp_hash, expires_at, attempts
            FROM password_reset_otps
            WHERE user_id = ?
        """, (user_id,)).fetchone()

        if not row:
            return False, "Request a new OTP first."

        if row["attempts"] >= 5:
            conn.execute("""
                DELETE FROM password_reset_otps
                WHERE user_id = ?
            """, (user_id,))

            conn.commit()

            return False, (
                "Too many incorrect attempts. Request a new OTP."
            )

        try:
            expiry = datetime.fromisoformat(row["expires_at"])
        except ValueError:
            expiry = datetime.min

        if datetime.utcnow() > expiry:
            conn.execute("""
                DELETE FROM password_reset_otps
                WHERE user_id = ?
            """, (user_id,))

            conn.commit()

            return False, "OTP expired. Request a new OTP."

        if not secrets.compare_digest(
            row["otp_hash"],
            _otp_digest(otp.strip())
        ):
            conn.execute("""
                UPDATE password_reset_otps
                SET attempts = attempts + 1
                WHERE user_id = ?
            """, (user_id,))

            conn.commit()

            return False, "Incorrect OTP."

        conn.execute("""
            UPDATE users
            SET password_hash = ?
            WHERE id = ? AND role = 'Patient'
        """, (hash_password(new_password), user_id))

        conn.execute("""
            DELETE FROM password_reset_otps
            WHERE user_id = ?
        """, (user_id,))

        conn.commit()

        return True, "Password reset successfully. You can now log in."

    finally:
        conn.close()


def show_login():
    st.title("Hospital Management System")
    st.subheader("Sign in")

    login_tab, forgot_tab = st.tabs([
        "Login",
        "Forgot Password"
    ])

    # LOGIN
    with login_tab:

        with st.form("login_form"):

            username = st.text_input("Username")

            password = st.text_input(
                "Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Login",
                use_container_width=True
            )

        if submitted:

            user = login(username, password)

            if user:
                st.session_state["user"] = user
                st.rerun()

            else:
                st.error("Invalid username or password.")

    # FORGOT PASSWORD
    with forgot_tab:

        st.caption(
            "Demo mode: OTP will be shown on this screen, "
            "not sent by SMS."
        )

        with st.form("request_patient_otp"):

            phone = st.text_input(
                "Registered patient phone number"
            )

            request = st.form_submit_button(
                "Generate Demo OTP",
                use_container_width=True
            )

        if request:

            if not phone.strip():

                st.error("Enter your registered phone number.")

            else:

                otp, message = _request_demo_otp(phone)

                st.info(message)

                if otp:

                    st.session_state["demo_reset_phone"] = phone.strip()

                    st.session_state["demo_reset_otp"] = otp

                    st.warning(
                        f"DEMO ONLY — Your OTP is: {otp}"
                    )

                    st.caption(
                        "This OTP expires in 5 minutes. "
                        "Do not use this demo flow for real patient accounts."
                    )

        reset_phone = st.session_state.get(
            "demo_reset_phone",
            ""
        )

        if reset_phone:

            st.markdown("---")

            st.write("### Verify OTP and set a new password")

            with st.form("verify_patient_otp"):

                otp_input = st.text_input(
                    "6-digit OTP",
                    max_chars=6
                )

                new_password = st.text_input(
                    "New password",
                    type="password"
                )

                confirm_password = st.text_input(
                    "Confirm new password",
                    type="password"
                )

                reset = st.form_submit_button(
                    "Verify and Reset Password",
                    use_container_width=True
                )

            if reset:

                if len(new_password) < 8:

                    st.error(
                        "Use at least 8 characters for the new password."
                    )

                elif new_password != confirm_password:

                    st.error("Passwords do not match.")

                elif (
                    len(otp_input.strip()) != 6
                    or not otp_input.strip().isdigit()
                ):

                    st.error("Enter the 6-digit OTP.")

                else:

                    ok, message = _reset_with_otp(
                        reset_phone,
                        otp_input,
                        new_password
                    )

                    if ok:

                        st.success(message)

                        st.session_state.pop(
                            "demo_reset_phone",
                            None
                        )

                        st.session_state.pop(
                            "demo_reset_otp",
                            None
                        )

                    else:

                        st.error(message)


def logout():
    st.session_state.pop("user", None)
    st.rerun()