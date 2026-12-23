
# import streamlit as st

# import auth
# import db
# import services

# st.markdown('<div class="page-title">Profile</div>', unsafe_allow_html=True)

# session_user = auth.current_user()
# user = db.get_user(session_user["id"])
# stats = db.user_stats(user["id"])

# if st.session_state.pop("profile_msg", None):
#     st.success("Your profile was updated.")

# c1, c2, c3, c4 = st.columns(4)
# c1.metric("Role", user["role"].title())
# c2.metric("Chats", stats["chats"])
# c3.metric("Questions asked", stats["questions"])
# c4.metric("Member since", user["created_at"][:10])

# st.markdown('<div class="panel-day">Your details</div>', unsafe_allow_html=True)
# with st.form("profile_form"):
#     name = st.text_input("Full name", value=user["name"])
#     st.text_input("Email", value=user["email"], disabled=True)
#     faculty = st.text_input("Faculty / Department", value=user["faculty"] or "")
#     saved = st.form_submit_button("Save changes", type="primary")
# if saved:
#     if not name.strip():
#         st.error("Name cannot be empty.")
#     else:
#         db.update_profile(user["id"], name.strip(), faculty.strip())
#         st.session_state.user = {**session_user, "name": name.strip(), "faculty": faculty.strip()}
#         st.session_state.profile_msg = True
#         st.rerun()

# st.markdown('<div class="panel-day">Change password</div>', unsafe_allow_html=True)
# with st.form("password_form", clear_on_submit=True):
#     current = st.text_input("Current password", type="password")
#     new1 = st.text_input("New password (at least 8 characters)", type="password")
#     new2 = st.text_input("Confirm new password", type="password")
#     changed = st.form_submit_button("Update password")
# if changed:
#     error = auth.change_password(user["id"], current, new1, new2)
#     st.error(error) if error else st.success("Password updated.")

# st.markdown('<div class="panel-day">Your data</div>', unsafe_allow_html=True)
# confirm = st.checkbox("I understand this permanently deletes all my saved chats")
# if st.button("Delete all my chats", icon=":material/delete:", disabled=not confirm):
#     services.clear_chats()
#     st.success("All your chats were deleted.")

# st.write("")
# if st.button("Log out", icon=":material/logout:"):
#     auth.logout()
#     st.rerun()

import streamlit as st

import auth
import db
import services

st.markdown('<div class="page-title">Profile</div>', unsafe_allow_html=True)

session_user = auth.current_user()
user = db.get_user(session_user["id"])
stats = db.user_stats(user["id"])

if st.session_state.pop("profile_msg", None):
    st.success("Your profile was updated.")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Role", user["role"].title())
c2.metric("Chats", stats["chats"])
c3.metric("Questions asked", stats["questions"])
c4.metric("Member since", user["created_at"][:10])

st.markdown('<div class="panel-day">Your details</div>', unsafe_allow_html=True)
with st.form("profile_form"):
    name = st.text_input("Full name", value=user["name"])
    st.text_input("Email", value=user["email"], disabled=True)
    faculty = st.text_input("Faculty / Department", value=user["faculty"] or "")
    saved = st.form_submit_button("Save changes", type="primary")
if saved:
    if not name.strip():
        st.error("Name cannot be empty.")
    else:
        db.update_profile(user["id"], name.strip(), faculty.strip())
        st.session_state.user = {**session_user, "name": name.strip(), "faculty": faculty.strip()}
        st.session_state.profile_msg = True
        st.rerun()

if auth.is_google_session():
    st.caption("You signed in with Google, so your password is managed by Google.")
else:
    st.markdown('<div class="panel-day">Change password</div>', unsafe_allow_html=True)
    with st.form("password_form", clear_on_submit=True):
        current = st.text_input("Current password", type="password")
        new1 = st.text_input("New password (at least 8 characters)", type="password")
        new2 = st.text_input("Confirm new password", type="password")
        changed = st.form_submit_button("Update password")
    if changed:
        error = auth.change_password(user["id"], current, new1, new2)
        st.error(error) if error else st.success("Password updated.")

st.markdown('<div class="panel-day">Your data</div>', unsafe_allow_html=True)
confirm = st.checkbox("I understand this permanently deletes all my saved chats")
if st.button("Delete all my chats", icon=":material/delete:", disabled=not confirm):
    services.clear_chats()
    st.success("All your chats were deleted.")

st.write("")
if st.button("Log out", icon=":material/logout:"):
    auth.logout()
    st.rerun()
