# import streamlit as st

# import auth
# import db
# import ui

# # the login screen has no sidebar
# st.markdown("<style>[data-testid='stSidebar'], [data-testid='stSidebarCollapsedControl'] {display:none}</style>",
#             unsafe_allow_html=True)

# _, middle, _ = st.columns([1, 1.4, 1])
# with middle:
#     ui.render_brand()
#     tab_login, tab_register = st.tabs(["Log in", "Register"])

#     with tab_login:
#         with st.form("login_form"):
#             email = st.text_input("Email")
#             password = st.text_input("Password", type="password")
#             submitted = st.form_submit_button("Log in", type="primary")
#         if submitted:
#             user, error = auth.login(email, password)
#             if error:
#                 st.error(error)
#             else:
#                 auth.login_session(user)
#                 st.rerun()

#     with tab_register:
#         if db.count_users() == 0:
#             st.info("No accounts exist yet. The first account you create becomes the administrator.")
#         with st.form("register_form"):
#             name = st.text_input("Full name")
#             reg_email = st.text_input("Email", key="reg_email")
#             faculty = st.text_input("Faculty / Department (optional)")
#             pw1 = st.text_input("Password (at least 8 characters)", type="password", key="reg_pw1")
#             pw2 = st.text_input("Confirm password", type="password", key="reg_pw2")
#             registered = st.form_submit_button("Create account", type="primary")
#         if registered:
#             user, error = auth.register(name, reg_email, pw1, pw2, faculty)
#             if error:
#                 st.error(error)
#             else:
#                 auth.login_session(user)
#                 st.rerun()

import streamlit as st

import auth
import db
import ui

# the login screen has no sidebar
st.markdown("<style>[data-testid='stSidebar'], [data-testid='stSidebarCollapsedControl'] {display:none}</style>",
            unsafe_allow_html=True)


@st.dialog("Please check your details")
def show_error(message: str) -> None:
    """Errors appear in a pop-up so they are always visible without scrolling."""
    st.error(message, icon=":material/error:")
    if st.button("OK", type="primary", key="dialog_ok"):
        st.rerun()


mode = st.session_state.setdefault("auth_mode", "login")

hero_col, card_col = st.columns([1.15, 1], gap="large", vertical_alignment="center")

with hero_col:
    ui.render_auth_hero()

with card_col, st.container(key="auth_card"):
    # --- Log in / Register switch (two buttons)
    with st.container(key="auth_toggle"):
        t_login, t_register = st.columns(2)
        if t_login.button("Log in", key="mode_login", type="primary" if mode == "login" else "secondary"):
            st.session_state.auth_mode = "login"
            st.rerun()
        if t_register.button("Register", key="mode_register", type="primary" if mode == "register" else "secondary"):
            st.session_state.auth_mode = "register"
            st.rerun()

    error_message = None

    if mode == "login":
        st.markdown('<div class="auth-heading">Welcome back</div>'
                    '<div class="auth-subheading">Log in to continue to your assistant.</div>',
                    unsafe_allow_html=True)
        with st.form("login_form"):
            email = st.text_input("Email", placeholder="name@example.com")
            password = st.text_input("Password", type="password", placeholder="Your password")
            submitted = st.form_submit_button("Log in", type="primary", icon=":material/login:")
        if submitted:
            user, error_message = auth.login(email, password)
            if user:
                auth.login_session(user)
                st.rerun()
    else:
        st.markdown('<div class="auth-heading">Create your account</div>'
                    '<div class="auth-subheading">Register to start asking PJI questions.</div>',
                    unsafe_allow_html=True)
        if db.count_users() == 0:
            st.info("No accounts exist yet. The first account you create becomes the administrator.")
        with st.form("register_form"):
            name = st.text_input("Full name", placeholder="Your full name")
            reg_email = st.text_input("Email", key="reg_email", placeholder="name@example.com")
            faculty = st.text_input("Faculty / Department (optional)", placeholder="e.g. FSKM")
            pw1 = st.text_input("Password", type="password", key="reg_pw1", placeholder="At least 8 characters")
            pw2 = st.text_input("Confirm password", type="password", key="reg_pw2", placeholder="Repeat your password")
            registered = st.form_submit_button("Create account", type="primary", icon=":material/person_add:")
        if registered:
            user, error_message = auth.register(name, reg_email, pw1, pw2, faculty)
            if user:
                auth.login_session(user)
                st.rerun()

    # --- Google sign-in
    st.markdown('<div class="auth-divider"><span>or</span></div>', unsafe_allow_html=True)
    if st.button("Continue with Google", key="google_btn"):
        if auth.google_configured():
            st.login("google")
        else:
            error_message = ("Google sign-in is not set up yet. Add your Google client details to "
                             ".streamlit/secrets.toml (see secrets.toml.example), then restart the app.")

    if error_message:
        show_error(error_message)