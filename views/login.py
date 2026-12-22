import streamlit as st

import auth
import db
import ui

# the login screen has no sidebar
st.markdown("<style>[data-testid='stSidebar'], [data-testid='stSidebarCollapsedControl'] {display:none}</style>",
            unsafe_allow_html=True)

_, middle, _ = st.columns([1, 1.4, 1])
with middle:
    ui.render_brand()
    tab_login, tab_register = st.tabs(["Log in", "Register"])

    with tab_login:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log in", type="primary")
        if submitted:
            user, error = auth.login(email, password)
            if error:
                st.error(error)
            else:
                auth.login_session(user)
                st.rerun()

    with tab_register:
        if db.count_users() == 0:
            st.info("No accounts exist yet. The first account you create becomes the administrator.")
        with st.form("register_form"):
            name = st.text_input("Full name")
            reg_email = st.text_input("Email", key="reg_email")
            faculty = st.text_input("Faculty / Department (optional)")
            pw1 = st.text_input("Password (at least 8 characters)", type="password", key="reg_pw1")
            pw2 = st.text_input("Confirm password", type="password", key="reg_pw2")
            registered = st.form_submit_button("Create account", type="primary")
        if registered:
            user, error = auth.register(name, reg_email, pw1, pw2, faculty)
            if error:
                st.error(error)
            else:
                auth.login_session(user)
                st.rerun()