import streamlit as st
import html
from datetime import date, time, datetime

from database import init_db, get_connection, hash_password
from auth import show_login, logout

from views import (
    dashboard,
    patients,
    doctors,
    appointments,
    medical_records,
    prescriptions,
    billing,
    registration_requests,
    admissions,
    doctor_comments,
    messages,
    death_reports,
    emergency_contacts
)


# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Hospital Management System",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_db()


# GLOBAL PROFESSIONAL DESIGN
# =====================================
def load_global_style():

    st.markdown("""
    <style>

    .stApp {
        background-color: #f4f7fb;
    }

    .main .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
        max-width: 1500px;
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(
            180deg,
            #102f50 0%,
            #174a73 100%
        );
    }

    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1.5rem;
    }

    [data-testid="stSidebar"] * {
        color: #ffffff;
    }

    [data-testid="stSidebar"] hr {
        border-color: rgba(255,255,255,0.2);
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        background: rgba(255,255,255,0.06);
        padding: 10px 12px;
        border-radius: 8px;
        margin-bottom: 5px;
        transition: 0.2s;
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
        background: rgba(255,255,255,0.18);
    }

    [data-testid="stSidebar"] [data-testid="stRadio"] label p {
        font-size: 14px;
        font-weight: 500;
    }

    [data-testid="stSidebar"] .stButton button {
        background-color: #eaf2fa;
        color: #17365d;
        border: none;
        border-radius: 9px;
        font-weight: 700;
        min-height: 42px;
    }

    [data-testid="stSidebar"] .stButton button:hover {
        background-color: #ffffff;
        color: #17365d;
    }

    .sidebar-brand {
        text-align: center;
        padding: 12px 5px 20px 5px;
    }

    .sidebar-logo {
        font-size: 42px;
    }

    .sidebar-title {
        color: white;
        font-size: 19px;
        font-weight: 800;
        margin-top: 5px;
    }

    .sidebar-subtitle {
        color: #c4d9ec;
        font-size: 11px;
    }

    .profile-card {
        background: rgba(255,255,255,0.12);
        border: 1px solid rgba(255,255,255,0.15);
        border-radius: 12px;
        padding: 14px;
        margin: 10px 0 18px 0;
    }

    .profile-name {
        color: white;
        font-size: 15px;
        font-weight: 700;
    }

    .profile-role {
        color: #d4e7f7;
        font-size: 12px;
        margin-top: 5px;
    }

    .top-header {
        background: white;
        border-radius: 14px;
        padding: 17px 22px;
        margin-bottom: 20px;
        border: 1px solid #e5eaf1;
        box-shadow: 0 3px 12px rgba(0,0,0,0.03);
    }

    .top-header-title {
        color: #17365d;
        font-size: 23px;
        font-weight: 800;
    }

    .top-header-subtitle {
        color: #718096;
        font-size: 13px;
        margin-top: 4px;
    }

    .stButton button {
        border-radius: 8px;
        font-weight: 600;
    }

    .stTextInput input,
    .stTextArea textarea,
    .stSelectbox div[data-baseweb="select"] {
        border-radius: 8px;
    }

    [data-testid="stDataFrame"] {
        border-radius: 10px;
        overflow: hidden;
    }

    [data-testid="stMetric"] {
        background: white;
        border: 1px solid #e5eaf1;
        padding: 16px;
        border-radius: 12px;
        box-shadow: 0 3px 10px rgba(0,0,0,0.03);
    }
    /* Logout Button */

    [data-testid="stSidebar"] .stButton button {
        background-color: #dc3545 !important;
        color: white !important;
        border: 1px solid #dc3545 !important;
        border-radius: 9px;
        font-weight: 700;
        min-height: 45px;
    }

    [data-testid="stSidebar"] .stButton button:hover {
        background-color: #a71d2a !important;
        color: white !important;
    }
    footer {
        visibility: hidden;
    }

    </style>
    """, unsafe_allow_html=True)


load_global_style()


# MENU ICONS
# ==========================================

MENU_ICONS = {
    "Dashboard": "🏠",
    "Registration Requests": "📝",
    "Admission Requests": "🏥",
    "Patients": "👥",
    "Doctors": "👨‍⚕️",
    "Appointments": "📅",
    "Medical Records": "📋",
    "Doctor Comments": "💬",
    "Messages & Notifications": "✉️",
    "Prescriptions": "💊",
    "Billing": "💰",
    "Death Reports": "📄",
    "Emergency Contacts": "🚨",
    "Emergency Help": "☎️"
}


# PUBLIC PRE-REGISTRATION
# ==========================================

def public_preregistration():

    st.markdown("""
    <div style="
        background: linear-gradient(120deg,#17365d,#2878b5);
        padding:35px;
        border-radius:15px;
        color:white;
        margin-bottom:25px;
    ">
        <div style="font-size:42px;">🏥</div>
        <h1 style="color:white;margin-bottom:5px;">
            Hospital Management
        </h1>
        <p style="color:#e2edfa;">
            Professional Healthcare Management Portal
        </p>
    </div>
    """, unsafe_allow_html=True)

    tab_login, tab_register = st.tabs([
        "🔐 Login",
        "📝 Pre-Register Before Visit"
    ])

    # LOGIN

    with tab_login:

        st.subheader("Welcome to NovaCare")

        show_login()

    # PATIENT PRE-REGISTRATION

    with tab_register:

        st.subheader("Patient Pre-Registration")

        st.caption(
            "Submit your registration request before visiting the hospital."
        )

        c = get_connection()

        try:

            doctor_rows = c.execute("""
                SELECT id, full_name, specialization
                FROM doctors
                ORDER BY full_name
            """).fetchall()

        finally:

            c.close()

        if not doctor_rows:

            st.info(
                "Pre-registration is unavailable until "
                "the hospital adds a doctor."
            )

        else:

            with st.form("public_patient_pre_registration"):

                name = st.text_input("Full name")

                c1, c2 = st.columns(2)

                age = c1.number_input(
                    "Age",
                    min_value=0,
                    max_value=120,
                    value=18
                )

                gender = c2.selectbox(
                    "Gender",
                    ["Not specified", "Female", "Male", "Other"]
                )

                phone = st.text_input("Phone number")

                address = st.text_area("Address")

                # PATIENT ACCOUNT CREATION

                st.markdown("### Create Patient Account")

                username = st.text_input("Create Username")

                password = st.text_input(
                    "Create Password",
                    type="password"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password"
                )

                # DOCTOR SELECTION

                dmap = {
                    f"{r['full_name']} — "
                    f"{r['specialization'] or 'General'}": r["id"]
                    for r in doctor_rows
                }

                doctor = st.selectbox(
                    "Choose doctor",
                    list(dmap)
                )

                # VISIT INFORMATION

                c3, c4 = st.columns(2)

                visit_date = c3.date_input(
                    "Expected visit date",
                    min_value=date.today()
                )

                visit_time = c4.time_input(
                    "Preferred time",
                    value=time(9, 0)
                )

                reason = st.text_area("Reason for visit")

                submit = st.form_submit_button(
                    "📨 Send Registration Request",
                    use_container_width=True
                )

           
            # FORM VALIDATION
            # ==================================

            if submit:

                if (
                    not name.strip()
                    or not phone.strip()
                    or not reason.strip()
                    or not username.strip()
                    or not password
                    or not confirm_password
                ):

                    st.error(
                        "Please complete all required fields."
                    )

                elif len(password) < 8:

                    st.error(
                        "Password must contain at least 8 characters."
                    )

                elif password != confirm_password:

                    st.error(
                        "Passwords do not match."
                    )

                else:

                    c = get_connection()

                    try:

                        # CHECK EXISTING USERNAME

                        existing_user = c.execute("""
                            SELECT id
                            FROM users
                            WHERE username = ?
                        """, (username.strip(),)).fetchone()

                        # CHECK PENDING REQUEST

                        pending_user = c.execute("""
                            SELECT id
                            FROM registration_requests
                            WHERE requested_username = ?
                            AND status = 'Pending'
                        """, (username.strip(),)).fetchone()

                        if existing_user or pending_user:

                            st.error(
                                "Username already exists. "
                                "Please choose another username."
                            )

                        else:

                            # SAVE REGISTRATION REQUEST

                            c.execute("""
                                INSERT INTO registration_requests
                                (
                                    full_name,
                                    age,
                                    gender,
                                    phone,
                                    address,
                                    doctor_id,
                                    visit_date,
                                    visit_time,
                                    reason,
                                    requested_username,
                                    requested_password_hash
                                )
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """, (
                                name.strip(),
                                int(age),
                                gender,
                                phone.strip(),
                                address.strip(),
                                dmap[doctor],
                                str(visit_date),
                                visit_time.strftime("%H:%M"),
                                reason.strip(),
                                username.strip(),
                                hash_password(password)
                            ))

                            c.commit()

                            st.success(
                                "Registration request sent successfully! "
                                "Please wait for Admin approval. "
                                "You can log in after approval."
                            )

                    except Exception as e:

                        c.rollback()

                        st.error(
                            f"Registration failed: {e}"
                        )

                    finally:

                        c.close()


# ROLE-BASED MENUS
# ==========================================

MENUS = {

    "Admin": [
        "Dashboard",
        "Registration Requests",
        "Admission Requests",
        "Patients",
        "Doctors",
        "Appointments",
        "Medical Records",
        "Doctor Comments",
        "Messages & Notifications",
        "Prescriptions",
        "Billing",
        "Death Reports",
        "Emergency Contacts"
    ],

    "Doctor": [
        "Dashboard",
        "Appointments",
        "Medical Records",
        "Doctor Comments",
        "Admission Requests",
        "Messages & Notifications",
        "Prescriptions",
        "Emergency Help"
    ],

    "Nurse": [
        "Dashboard",
        "Admission Requests",
        "Medical Records",
        "Doctor Comments",
        "Messages & Notifications",
        "Emergency Help"
    ],

    "Receptionist": [
        "Dashboard",
        "Patients",
        "Doctors",
        "Appointments",
        "Billing",
        "Admission Requests",
        "Emergency Help"
    ],

    "Patient": [
        "Dashboard",
        "Appointments",
        "Medical Records",
        "Doctor Comments",
        "Admission Requests",
        "Messages & Notifications",
        "Prescriptions",
        "Billing",
        "Emergency Help"
    ]
}


# PAGE ROUTES
# ==========================================

ROUTES = {

    "Dashboard": dashboard,
    "Registration Requests": registration_requests,
    "Admission Requests": admissions,
    "Patients": patients,
    "Doctors": doctors,
    "Appointments": appointments,
    "Medical Records": medical_records,
    "Doctor Comments": doctor_comments,
    "Messages & Notifications": messages,
    "Prescriptions": prescriptions,
    "Billing": billing,
    "Death Reports": death_reports,
    "Emergency Contacts": emergency_contacts,
    "Emergency Help": emergency_contacts

}


# MAIN APPLICATION
# ==========================================

if "user" not in st.session_state:

    public_preregistration()

    st.stop()


# LOGGED-IN USER
# ==========================================

user = st.session_state["user"]

role = user["role"]

user_name = html.escape(str(user["full_name"]))

available_menus = MENUS.get(role, ["Dashboard"])


# SIDEBAR DESIGN
# ==========================================

st.sidebar.markdown("""
<div class="sidebar-brand">
    <div class="sidebar-logo">🏥</div>
    <div class="sidebar-title">
        HOSPITAL SYSTEM
    </div>
    <div class="sidebar-subtitle">
        MANAGEMENT PORTAL
    </div>
</div>
""", unsafe_allow_html=True)


st.sidebar.markdown("---")


st.sidebar.markdown(f"""
<div class="profile-card">
    <div style="font-size:25px;">👤</div>
    <div class="profile-name">{user_name}</div>
    <div class="profile-role">
        {html.escape(role)} Account
    </div>
</div>
""", unsafe_allow_html=True)


st.sidebar.markdown("### 📌 Navigation")


page = st.sidebar.radio(
    "Select Page",
    available_menus,
    format_func=lambda x: f"{MENU_ICONS.get(x, '📌')}  {x}",
    label_visibility="collapsed"
)


# DATABASE CONNECTION
# ==========================================

conn = get_connection()

try:

    # UNREAD MESSAGE NOTIFICATION
    # ======================================

    unread = conn.execute("""
        SELECT COUNT(*)
        FROM messages
        WHERE recipient_user_id=?
        AND is_read=0
    """, (user["id"],)).fetchone()[0]


    if unread > 0:

        st.sidebar.markdown("---")

        st.sidebar.warning(
            f"🔔 {unread} unread message(s)"
        )



    # SIDEBAR INFORMATION
    # ======================================

    st.sidebar.markdown("---")

    st.sidebar.caption(
        "🏥 Hospital Management System"
    )

    st.sidebar.caption(
        "Academic Demonstration Prototype"
    )


    # LOGOUT BUTTON
    # ======================================

    st.sidebar.markdown("---")

    if st.sidebar.button(
        "🚪 Logout",
        use_container_width=True
    ):

        logout()


    # MAIN PAGE HEADER
    # ======================================

    page_icon = MENU_ICONS.get(page, "📌")

    current_date = datetime.now().strftime("%d %B %Y")

    st.markdown(
        f"""<div class="top-header">
        <div class="top-header-title">
        {page_icon} {html.escape(page)}
        </div>
        <div class="top-header-subtitle">
        Hospital Management System |
        {html.escape(role)} |
        {current_date}
        </div>
        </div>""",
        unsafe_allow_html=True
    )


    # PAGE ROUTING
    # ======================================

    if page in ROUTES:

        ROUTES[page].show(conn, user)

    else:

        st.error("Page not found.")


finally:

    conn.close()


# APPLICATION FOOTER
# ==========================================

st.markdown("---")

st.caption(
    "🏥 Hospital Management System "
    "| Academic Demonstration Prototype "
    "| Use fictional data only."
)