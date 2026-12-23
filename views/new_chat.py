# import streamlit as st

# import services

# CHAT_HEIGHT = 460

# chat = services.get_active_chat()
# left, right = st.columns([1, 2.6], gap="medium")

# # ---- right: conversation + input (built first so the history panel sees new titles)
# with right:
#     head_back, head_title = st.columns([0.07, 0.93], vertical_alignment="center")
#     with head_back:
#         if st.button("", icon=":material/arrow_back:", key="back_home", type="tertiary"):
#             st.switch_page("views/home.py")
#     head_title.markdown(f'<div class="chat-title">{chat["title"]}</div>', unsafe_allow_html=True)

#     box = st.container(height=CHAT_HEIGHT, border=False, key="chat_box")
#     typed = st.chat_input("Type your question here...")

# prompt = typed or st.session_state.pop("pending_prompt", None)
# if prompt and prompt.strip():
#     services.add_message(chat, "user", prompt.strip())

# # ---- left: history panel
# with left, st.container(key="history_panel"):
#     top_l, top_r = st.columns([1, 1], vertical_alignment="center")
#     top_l.markdown('<div class="panel-title">My Chats</div>', unsafe_allow_html=True)
#     if top_r.button("New Chat", icon=":material/add:", type="tertiary", key="panel_new"):
#         services.new_chat()
#         st.rerun()

#     chats = services.saved_chats()
#     if not chats:
#         st.caption("No conversations yet. Ask a question to get started.")
#     last_label = None
#     for c in chats:
#         label = services.day_label(c["messages"][-1]["time"])
#         if label != last_label:
#             st.markdown(f'<div class="panel-day">{label}</div>', unsafe_allow_html=True)
#             last_label = label
#         is_active = c["id"] == chat["id"]
#         if st.button(c["title"], key=f"h_{c['id']}", use_container_width=True,
#                      type="primary" if is_active else "secondary"):
#             services.open_chat(c["id"])
#             st.rerun()

#     if chats and st.button("Clear all chats", icon=":material/delete:", key="panel_clear",
#                            use_container_width=True):
#         services.clear_chats()
#         st.rerun()

# # ---- messages (rendered last: includes the new question, then the AI answer)
# with box:
#     if not chat["messages"]:
#         st.markdown('<div class="empty-chat">Ask me anything about grants, publications, '
#                     'industry collaboration or alumni.</div>', unsafe_allow_html=True)
#     for m in chat["messages"]:
#         avatar = ":material/person:" if m["role"] == "user" else ":material/smart_toy:"
#         with st.chat_message(m["role"], avatar=avatar):
#             st.markdown(m["content"])
#             if m.get("sources"):
#                 with st.expander("Sources", icon=":material/source:"):
#                     for src in m["sources"]:
#                         st.markdown(f"**{src['title']}** › {src['section']}  \n"
#                                     f"<span class='muted'>{src['category'].replace('_', ' ').title()}</span>",
#                                     unsafe_allow_html=True)
#             st.caption(services.fmt_time(m["time"]))

#     if chat["messages"] and chat["messages"][-1]["role"] == "user":
#         with st.chat_message("assistant", avatar=":material/smart_toy:"):
#             with st.spinner("Searching the PJI documents..."):
#                 try:
#                     answer, sources = services.generate_response(chat["messages"])
#                     services.add_message(chat, "assistant", answer, sources=sources)
#                 except Exception as exc:  # network / quota / invalid key
#                     st.error(f"Unable to generate response: {exc}")
#                     answer = None
#         if answer:
#             st.rerun()

# st.markdown('<div class="disclaimer">Smart Assistant can make mistakes. '
#             'Please verify important information.</div>', unsafe_allow_html=True)
import time

import streamlit as st

import auth
import services

CHAT_HEIGHT = 460


def _save_reaction(msg_id: int, key: str) -> None:
    value = st.session_state.get(key)          # st.feedback('thumbs'): 1 = up, 0 = down
    if value is not None:
        services.save_reaction(msg_id, int(value))


is_admin = auth.current_user()["role"] == "admin"     # admins view feedback, they do not give it
chat = services.get_active_chat()
left, right = st.columns([1, 2.6], gap="medium")

# ---- right: conversation + input (built first so the history panel sees new titles)
with right:
    head_back, head_title = st.columns([0.07, 0.93], vertical_alignment="center")
    with head_back:
        if st.button("", icon=":material/arrow_back:", key="back_home", type="tertiary"):
            st.switch_page("views/home.py")
    head_title.markdown(f'<div class="chat-title">{chat["title"]}</div>', unsafe_allow_html=True)

    box = st.container(height=CHAT_HEIGHT, border=False, key="chat_box")
    typed = st.chat_input("Type your question here...")

prompt = typed or st.session_state.pop("pending_prompt", None)
if prompt and prompt.strip():
    services.add_message(chat, "user", prompt.strip())

# ---- left: history panel
with left, st.container(key="history_panel"):
    top_l, top_r = st.columns([1, 1], vertical_alignment="center")
    top_l.markdown('<div class="panel-title">My Chats</div>', unsafe_allow_html=True)
    if top_r.button("New Chat", icon=":material/add:", type="tertiary", key="panel_new"):
        services.new_chat()
        st.rerun()

    chats = services.saved_chats()
    if not chats:
        st.caption("No conversations yet. Ask a question to get started.")
    last_label = None
    for c in chats:
        label = services.day_label(c["last_time"])
        if label != last_label:
            st.markdown(f'<div class="panel-day">{label}</div>', unsafe_allow_html=True)
            last_label = label
        is_active = c["id"] == chat["id"]
        if st.button(c["title"], key=f"h_{c['id']}",
                     type="primary" if is_active else "secondary"):
            services.open_chat(c["id"])
            st.rerun()

    if chats and st.button("Clear all chats", icon=":material/delete:", key="panel_clear"):
        services.clear_chats()
        st.rerun()

# ---- messages (rendered last: includes the new question, then the AI answer)
with box:
    if not chat["messages"]:
        st.markdown('<div class="empty-chat">Ask me anything about grants, publications, '
                    'industry collaboration or alumni.</div>', unsafe_allow_html=True)
    for m in chat["messages"]:
        avatar = ":material/person:" if m["role"] == "user" else ":material/smart_toy:"
        with st.chat_message(m["role"], avatar=avatar):
            st.markdown(m["content"])
            if m.get("sources"):
                with st.expander("Sources", icon=":material/source:"):
                    for src in m["sources"]:
                        st.markdown(f"**{src['title']}** › {src['section']}  \n"
                                    f"<span class='muted'>{src['category'].replace('_', ' ').title()}</span>",
                                    unsafe_allow_html=True)
            st.caption(services.fmt_time(m["time"]))
            if m["role"] == "assistant" and not is_admin:
                if m.get("reaction") is None:
                    key = f"fb_{m['id']}"
                    st.feedback("thumbs", key=key, on_change=_save_reaction, args=(m["id"], key))
                else:
                    st.caption("Marked helpful" if m["reaction"] == 1 else "Marked not helpful")

    if chat["messages"] and chat["messages"][-1]["role"] == "user":
        with st.chat_message("assistant", avatar=":material/smart_toy:"):
            with st.spinner("Searching the PJI documents..."):
                try:
                    started = time.perf_counter()
                    answer, sources = services.generate_response(chat["messages"])
                    elapsed_ms = int((time.perf_counter() - started) * 1000)   # for the evaluation (Eq. 3.2)
                    services.add_message(chat, "assistant", answer, sources=sources, response_ms=elapsed_ms)
                except Exception as exc:  # network / quota / invalid key
                    st.error(f"Unable to generate response: {exc}")
                    answer = None
        if answer:
            st.rerun()

st.markdown('<div class="disclaimer">Smart Assistant can make mistakes. '
            'Please verify important information.</div>', unsafe_allow_html=True)