# import streamlit as st

# import services

# st.markdown('<div class="page-title">My Chats</div>', unsafe_allow_html=True)
# chats = services.saved_chats()

# if not chats:
#     st.info("You have no saved conversations yet. Start one from **New Chat**.")
#     if st.button("Start a chat", icon=":material/add:", type="primary"):
#         services.new_chat()
#         st.session_state.keep_chat = True
#         st.switch_page("views/new_chat.py")

# if chats:
#     query = st.text_input("Search", placeholder="Search your chats...", label_visibility="collapsed",
#                           icon=":material/search:")
#     shown = [c for c in chats if query.lower() in c["title"].lower()] if query else chats
#     if query and not shown:
#         st.caption("No chats match your search.")

#     last_label = None
#     for c in shown:
#         label = services.day_label(c["messages"][-1]["time"])
#         if label != last_label:
#             st.markdown(f'<div class="panel-day">{label}</div>', unsafe_allow_html=True)
#             last_label = label
#         with st.container(border=True):
#             info, open_col, del_col = st.columns([6, 1.2, 1], vertical_alignment="center")
#             n = len(c["messages"])
#             info.markdown(f"**{c['title']}**  \n"
#                           f"<span class='muted'>{n} message{'s' if n != 1 else ''} · "
#                           f"{services.fmt_time(c['messages'][-1]['time'])}</span>",
#                           unsafe_allow_html=True)
#             if open_col.button("Open", key=f"open_{c['id']}", use_container_width=True):
#                 services.open_chat(c["id"])
#                 st.session_state.keep_chat = True
#                 st.switch_page("views/new_chat.py")
#             if del_col.button("", key=f"del_{c['id']}", icon=":material/delete:", help="Delete chat"):
#                 services.delete_chat(c["id"])
#                 st.rerun()

#     st.write("")
#     if st.button("Clear all chats", icon=":material/delete_sweep:"):
#         services.clear_chats()
#         st.rerun()

import streamlit as st

import services

st.markdown('<div class="page-title">My Chats</div>', unsafe_allow_html=True)
chats = services.saved_chats()

if not chats:
    st.info("You have no saved conversations yet. Start one from **New Chat**.")
    if st.button("Start a chat", icon=":material/add:", type="primary"):
        services.new_chat()
        st.session_state.keep_chat = True
        st.switch_page("views/new_chat.py")

if chats:
    query = st.text_input("Search", placeholder="Search your chats...", label_visibility="collapsed",
                          icon=":material/search:")
    shown = [c for c in chats if query.lower() in c["title"].lower()] if query else chats
    if query and not shown:
        st.caption("No chats match your search.")

    last_label = None
    for c in shown:
        label = services.day_label(c["last_time"])
        if label != last_label:
            st.markdown(f'<div class="panel-day">{label}</div>', unsafe_allow_html=True)
            last_label = label
        with st.container(border=True):
            info, open_col, del_col = st.columns([6, 1.2, 1], vertical_alignment="center")
            n = c["n_messages"]
            info.markdown(f"**{c['title']}**  \n"
                          f"<span class='muted'>{n} message{'s' if n != 1 else ''} · "
                          f"{services.fmt_time(c['last_time'])}</span>",
                          unsafe_allow_html=True)
            if open_col.button("Open", key=f"open_{c['id']}"):
                services.open_chat(c["id"])
                st.session_state.keep_chat = True
                st.switch_page("views/new_chat.py")
            if del_col.button("", key=f"del_{c['id']}", icon=":material/delete:", help="Delete chat"):
                services.delete_chat(c["id"])
                st.rerun()

    st.write("")
    if st.button("Clear all chats", icon=":material/delete_sweep:"):
        services.clear_chats()
        st.rerun()