# import json

# import streamlit as st

# import services

# st.markdown('<div class="page-title">Announcements</div>', unsafe_allow_html=True)

# path = services.BASE_DIR / "data" / "announcements.json"
# items = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []

# if not items:
#     st.info("No announcements at the moment.")
# for item in sorted(items, key=lambda i: i.get("date", ""), reverse=True):
#     with st.container(border=True):
#         st.markdown(f'<span class="tag">{item.get("tag", "General")}</span> '
#                     f'<span class="muted">{item.get("date", "")}</span>', unsafe_allow_html=True)
#         st.markdown(f"**{item['title']}**")
#         st.write(item.get("body", ""))

import streamlit as st

import auth
import db

TAGS = ["General", "Research", "Publication", "Industry", "Alumni"]

st.markdown('<div class="page-title">Announcements</div>', unsafe_allow_html=True)
me = auth.current_user()
is_admin = me["role"] == "admin"

# ---- admin only: post a new announcement
if is_admin:
    with st.expander("New announcement", icon=":material/add:"):
        with st.form("news_form", clear_on_submit=True):
            title = st.text_input("Title")
            tag = st.selectbox("Tag", TAGS)
            body = st.text_area("Message", height=100)
            posted = st.form_submit_button("Post announcement", type="primary")
        if posted:
            if title.strip() and body.strip():
                db.add_announcement(title.strip(), body.strip(), tag, me["id"])
                st.success("Announcement posted.")
                st.rerun()
            else:
                st.error("Please fill in the title and the message.")

items = db.list_announcements()
if not items:
    st.info("No announcements at the moment.")

editing = st.session_state.get("editing_announcement")
for item in items:
    with st.container(border=True):
        if is_admin and editing == item["id"]:
            with st.form(f"edit_form_{item['id']}"):
                e_title = st.text_input("Title", value=item["title"])
                e_tag = st.selectbox("Tag", TAGS, index=TAGS.index(item["tag"]) if item["tag"] in TAGS else 0)
                e_body = st.text_area("Message", value=item["body"], height=100)
                save_col, cancel_col = st.columns(2)
                saved = save_col.form_submit_button("Save changes", type="primary")
                cancelled = cancel_col.form_submit_button("Cancel")
            if saved:
                if e_title.strip() and e_body.strip():
                    db.update_announcement(item["id"], e_title.strip(), e_body.strip(), e_tag)
                    st.session_state.pop("editing_announcement", None)
                    st.rerun()
                else:
                    st.error("Please fill in the title and the message.")
            if cancelled:
                st.session_state.pop("editing_announcement", None)
                st.rerun()
        else:
            head, actions = st.columns([5, 1.4], vertical_alignment="top")
            head.markdown(f'<span class="tag">{item["tag"]}</span> '
                          f'<span class="muted">{item["created_at"][:10]}</span>', unsafe_allow_html=True)
            if is_admin:
                edit_col, del_col = actions.columns(2)
                if edit_col.button("", key=f"edit_{item['id']}", icon=":material/edit:", help="Edit"):
                    st.session_state.editing_announcement = item["id"]
                    st.rerun()
                if del_col.button("", key=f"del_{item['id']}", icon=":material/delete:", help="Delete"):
                    db.delete_announcement(item["id"])
                    st.rerun()
            st.markdown(f"**{item['title']}**")
            st.write(item["body"])