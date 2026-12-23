# # """Entry point. Sets up the page once, draws the shared layout, then runs the selected view."""
# # import streamlit as st

# # st.set_page_config(
# #     page_title="Smart Digital Assistant - UiTM Kuala Terengganu",
# #     page_icon="static/icons/bot.png",
# #     layout="wide",
# #     initial_sidebar_state="expanded",
# # )

# # import services
# # import ui

# # if not services.get_api_key():
# #     st.error("API key not found. Please set GEMINI_API_KEY in your .env file.")
# #     st.stop()

# # services.init_state()
# # ui.load_css()

# # home = st.Page("views/home.py", title="Home", icon=":material/home:", default=True)
# # new_chat = st.Page("views/new_chat.py", title="New Chat", icon=":material/chat:", url_path="new-chat")
# # my_chats = st.Page("views/my_chats.py", title="My Chats", icon=":material/chat_bubble_outline:", url_path="my-chats")
# # sources = st.Page("views/knowledge_sources.py", title="Knowledge Sources", icon=":material/menu_book:", url_path="knowledge-sources")
# # news = st.Page("views/announcements.py", title="Announcements", icon=":material/campaign:", url_path="announcements")
# # feedback = st.Page("views/feedback.py", title="Feedback", icon=":material/edit_square:", url_path="feedback")
# # about = st.Page("views/about.py", title="About", icon=":material/info:", url_path="about")

# # pages = [home, new_chat, my_chats, sources, news, feedback, about]
# # current = st.navigation(pages, position="hidden")   # we draw our own sidebar menu

# # # Clicking "New Chat" in the menu should open a blank chat, but arriving from Home / My Chats
# # # (keep_chat flag) must keep the chat that was just selected or started.
# # previous = st.session_state.get("_page")
# # if current is new_chat and previous != new_chat.title and not st.session_state.pop("keep_chat", False):
# #     active = st.session_state.chats.get(st.session_state.active_chat_id)
# #     if active is None or active["messages"]:
# #         services.new_chat()
# # st.session_state["_page"] = current.title

# # ui.render_sidebar({p.title: (p, p.title, p.icon) for p in pages})
# # ui.render_topbar()
# # current.run()
# # ui.render_footer()


# """Entry point. Sets up the page once, draws the shared layout, then runs the selected view."""
# import streamlit as st

# st.set_page_config(
#     page_title="PJI Digital Assistant - UiTM Kuala Terengganu",
#     page_icon="static/icons/bot.png",
#     layout="wide",
#     initial_sidebar_state="expanded",
# )

# import services
# import ui

# if not services.get_api_key():
#     st.error("API key not found. Please set GEMINI_API_KEY in your .env file.")
#     st.stop()

# services.init_state()
# ui.load_css()

# # Build the vector index once, up front, so the first question is not slow.
# # Tried only once per browser session so a quota problem cannot block every click.
# if not st.session_state.get("index_checked"):
#     st.session_state.index_checked = True
#     try:
#         import rag
#         rag.get_index()
#     except Exception as exc:
#         st.warning(f"The knowledge index could not be built yet: {exc}")

# home = st.Page("views/home.py", title="Home", icon=":material/home:", default=True)
# new_chat = st.Page("views/new_chat.py", title="New Chat", icon=":material/chat:", url_path="new-chat")
# my_chats = st.Page("views/my_chats.py", title="My Chats", icon=":material/chat_bubble_outline:", url_path="my-chats")
# sources = st.Page("views/knowledge_sources.py", title="Knowledge Sources", icon=":material/menu_book:", url_path="knowledge-sources")
# news = st.Page("views/announcements.py", title="Announcements", icon=":material/campaign:", url_path="announcements")
# feedback = st.Page("views/feedback.py", title="Feedback", icon=":material/edit_square:", url_path="feedback")
# about = st.Page("views/about.py", title="About", icon=":material/info:", url_path="about")

# pages = [home, new_chat, my_chats, sources, news, feedback, about]
# current = st.navigation(pages, position="hidden")   # we draw our own sidebar menu

# # Clicking "New Chat" in the menu should open a blank chat, but arriving from Home / My Chats
# # (keep_chat flag) must keep the chat that was just selected or started.
# previous = st.session_state.get("_page")
# if current is new_chat and previous != new_chat.title and not st.session_state.pop("keep_chat", False):
#     active = st.session_state.chats.get(st.session_state.active_chat_id)
#     if active is None or active["messages"]:
#         services.new_chat()
# st.session_state["_page"] = current.title

# ui.render_sidebar({p.title: (p, p.title, p.icon) for p in pages})
# ui.render_topbar()
# current.run()
# ui.render_footer()

"""Entry point. Sets up the page once, handles login, draws the shared layout, runs the selected view."""
import streamlit as st

st.set_page_config(
    page_title="PJI Digital Assistant - UiTM Kuala Terengganu",
    page_icon="static/icons/bot.png",
    layout="wide",
    initial_sidebar_state="expanded",
)

import auth
import db
import services
import ui

if not services.get_api_key():
    st.error("API key not found. Please set GEMINI_API_KEY in your .env file.")
    st.stop()



@st.cache_resource(show_spinner=False)
def setup_database() -> bool:
    db.init_db()                  # raises if MySQL is unreachable or schema.sql was not imported
    return True


try:
    setup_database()
except Exception as exc:
    st.error("Cannot use the MySQL database. Check that MySQL is running (XAMPP / MAMP), that the DB_* "
             "settings in your .env file are correct, and that schema.sql was imported in phpMyAdmin.")
    st.code(str(exc))
    st.stop()

services.init_state()
ui.load_css()

# ---- not logged in: only the login / register page exists
user = auth.current_user() or auth.sync_google_user()
if not user:
    login_page = st.Page("views/login.py", title="Log in", url_path="login", default=True)
    st.navigation([login_page], position="hidden").run()
    st.stop()

# ---- build the vector index once after login, so the first question is not slow.
# Tried once per browser session so a quota problem cannot block every click.
if not st.session_state.get("index_checked"):
    st.session_state.index_checked = True
    try:
        import rag
        rag.get_index()
    except Exception as exc:
        st.warning(f"The knowledge index could not be built yet: {exc}")

is_admin = user["role"] == "admin"

home = st.Page("views/home.py", title="Home", icon=":material/home:", default=True)
new_chat = st.Page("views/new_chat.py", title="New Chat", icon=":material/chat:", url_path="new-chat")
my_chats = st.Page("views/my_chats.py", title="My Chats", icon=":material/chat_bubble_outline:", url_path="my-chats")
sources = st.Page("views/knowledge_sources.py", title="Knowledge Sources", icon=":material/menu_book:", url_path="knowledge-sources")
news = st.Page("views/announcements.py", title="Announcements", icon=":material/campaign:", url_path="announcements")
feedback = st.Page("views/feedback.py", title="Feedback Report" if is_admin else "Feedback",
                   icon=":material/edit_square:", url_path="feedback")
about = st.Page("views/about.py", title="About", icon=":material/info:", url_path="about")
profile = st.Page("views/profile.py", title="Profile", icon=":material/person:", url_path="profile")
admin = st.Page("views/admin.py", title="Admin", icon=":material/admin_panel_settings:", url_path="admin")

# Who can open what. Pages that are not in this list cannot be opened at all.
pages = [home, new_chat, my_chats]
if is_admin:
    pages.append(sources)                 # Knowledge Sources: admin only
pages += [news, feedback, about, profile]
if is_admin:
    pages.append(admin)                   # Admin: admin only
current = st.navigation(pages, position="hidden")   # we draw our own sidebar menu

# Clicking "New Chat" in the menu should open a blank chat, but arriving from Home / My Chats
# (keep_chat flag) must keep the chat that was just selected or started.
previous = st.session_state.get("_page")
if current is new_chat and previous != new_chat.title and not st.session_state.pop("keep_chat", False):
    services.new_chat()          # re-uses the open chat if it is still empty
st.session_state["_page"] = current.title

ui.render_sidebar({p.title: (p, p.title, p.icon) for p in pages}, user)
ui.render_topbar(user["name"])
current.run()
ui.render_footer()