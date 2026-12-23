# import re
# from pathlib import Path

# import streamlit as st

# import auth
# import db
# import services

# st.markdown('<div class="page-title">Admin</div>', unsafe_allow_html=True)
# me = auth.current_user()

# if me["role"] != "admin":
#     st.error("This page is only for administrators.")
# else:
#     tab_over, tab_fb, tab_news, tab_docs, tab_users = st.tabs(
#         ["Overview", "Feedback", "Announcements", "Knowledge documents", "Users"])

#     with tab_over:
#         s = db.system_summary()
#         a, b, c = st.columns(3)
#         a.metric("Users", s["users"])
#         b.metric("Chats", s["chats"])
#         c.metric("Questions asked", s["questions"])
#         d, e, f = st.columns(3)
#         d.metric("Avg response time", f"{s['avg_response_ms'] / 1000:.1f} s" if s["avg_response_ms"] else "-")
#         e.metric("Avg rating (1-5)", s["avg_rating"] or "-")
#         f.metric("Answer thumbs", f"{s['thumbs_up']} up / {s['thumbs_down']} down")

#     with tab_fb:
#         rows = db.list_feedback()
#         if rows:
#             st.dataframe(rows, hide_index=True)
#         else:
#             st.info("No feedback yet.")

#     with tab_news:
#         with st.form("news_form", clear_on_submit=True):
#             title = st.text_input("Title")
#             tag = st.selectbox("Tag", ["General", "Research", "Publication", "Industry", "Alumni"])
#             body = st.text_area("Message", height=100)
#             posted = st.form_submit_button("Post announcement", type="primary")
#         if posted:
#             if title.strip() and body.strip():
#                 db.add_announcement(title.strip(), body.strip(), tag, me["id"])
#                 st.success("Announcement posted.")
#             else:
#                 st.error("Please fill in the title and the message.")
#         for item in db.list_announcements():
#             with st.container(border=True):
#                 left, right = st.columns([6, 1], vertical_alignment="center")
#                 left.markdown(f"**{item['title']}**  \n<span class='muted'>{item['tag']} · "
#                               f"{item['created_at'][:10]}</span>", unsafe_allow_html=True)
#                 if right.button("", key=f"delnews_{item['id']}", icon=":material/delete:", help="Delete"):
#                     db.delete_announcement(item["id"])
#                     st.rerun()

#     with tab_docs:
#         services.sync_knowledge_documents()
#         docs = db.list_documents()
#         st.dataframe(docs, hide_index=True)
#         st.caption("After adding a document, open **Knowledge Sources** and press **Rebuild index** "
#                    "so the chatbot can search it.")
#         existing = sorted({d["category"] for d in docs})
#         with st.form("upload_form", clear_on_submit=True):
#             category = st.selectbox("Category", existing + ["(new category)"])
#             new_cat = st.text_input("New category name (only if you chose '(new category)')")
#             upload = st.file_uploader("Document", type=["md", "txt", "pdf"])
#             added = st.form_submit_button("Add document", type="primary")
#         if added:
#             cat = re.sub(r"[^a-z0-9_]+", "_", (new_cat if category == "(new category)" else category).strip().lower()).strip("_")
#             if not upload or not cat:
#                 st.error("Choose a file and a category.")
#             else:
#                 filename = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(upload.name).name)[-150:]
#                 target = services.KB_DIR / cat
#                 target.mkdir(parents=True, exist_ok=True)
#                 (target / filename).write_bytes(upload.getvalue())
#                 services.load_knowledge_base.clear()
#                 services.sync_knowledge_documents(uploaded_by=me["id"])
#                 st.success(f"Saved {cat}/{filename}. Now press Rebuild index on the Knowledge Sources page.")

#     with tab_users:
#         users = db.list_users()
#         st.dataframe(users, hide_index=True)
#         others = [u for u in users if u["id"] != me["id"]]
#         if others:
#             with st.form("role_form"):
#                 who = st.selectbox("User", others, format_func=lambda u: f"{u['name']} ({u['email']})")
#                 role = st.selectbox("Role", ["lecturer", "admin"])
#                 apply = st.form_submit_button("Change role")
#             if apply:
#                 db.set_role(who["id"], role)
#                 st.success("Role updated.")
#                 st.rerun()

import streamlit as st

import auth
import db

st.markdown('<div class="page-title">Admin</div>', unsafe_allow_html=True)
me = auth.current_user()

if me["role"] != "admin":
    st.error("This page is only for administrators.")
else:
    st.caption("Announcements, feedback and knowledge documents are managed on their own pages in the menu.")
    tab_over, tab_users = st.tabs(["Overview", "Users"])

    with tab_over:
        s = db.system_summary()
        a, b, c = st.columns(3)
        a.metric("Users", s["users"])
        b.metric("Chats", s["chats"])
        c.metric("Questions asked", s["questions"])
        d, e, f = st.columns(3)
        d.metric("Avg response time", f"{s['avg_response_ms'] / 1000:.1f} s" if s["avg_response_ms"] else "-")
        e.metric("Avg rating (1-5)", s["avg_rating"] or "-")
        f.metric("Answer thumbs", f"{s['thumbs_up']} up / {s['thumbs_down']} down")

    with tab_users:
        users = db.list_users()
        st.dataframe(users, hide_index=True)
        others = [u for u in users if u["id"] != me["id"]]
        if others:
            with st.form("role_form"):
                who = st.selectbox("User", others, format_func=lambda u: f"{u['name']} ({u['email']})")
                role = st.selectbox("Role", ["lecturer", "admin"])
                apply = st.form_submit_button("Change role")
            if apply:
                db.set_role(who["id"], role)
                st.success("Role updated.")
                st.rerun()