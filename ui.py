# """Shared layout pieces: CSS, sidebar, top bar, footer, icons."""
# from __future__ import annotations

# import base64
# from functools import lru_cache
# from pathlib import Path

# import streamlit as st

# BASE_DIR = Path(__file__).resolve().parent


# def _svg(paths: str, size: int = 24) -> str:
#     return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
#             'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
#             f'stroke-linecap="round" stroke-linejoin="round">{paths}</svg>')


# ICONS = {
#     "file": _svg('<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/>'
#                  '<path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/>'
#                  '<path d="M16 17H8"/>', 30),
#     "book": _svg('<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/>'
#                  '<path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>', 30),
#     "briefcase": _svg('<rect width="20" height="14" x="2" y="7" rx="2" ry="2"/>'
#                       '<path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>', 30),
#     "users": _svg('<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
#                   '<circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/>'
#                   '<path d="M16 3.13a4 4 0 0 1 0 7.75"/>', 30),
#     "help": _svg('<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/>'
#                  '<path d="M12 17h.01"/>', 22),
#     "user": _svg('<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>', 22),
# }


# def load_css() -> None:
#     css = (BASE_DIR / "assets" / "style.css").read_text(encoding="utf-8")
#     st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


# @lru_cache(maxsize=1)
# def _crest_b64() -> str:
#     return base64.b64encode((BASE_DIR / "static" / "images" / "uitm_crest.png").read_bytes()).decode()


# def render_sidebar(pages: dict) -> None:
#     """pages: {key: (st.Page, label, material_icon)} in display order."""
#     with st.sidebar:
#         st.markdown(
#             f"""<div class="sidebar-logo">
#                   <img src="data:image/png;base64,{_crest_b64()}" alt="UiTM crest">
#                   <div><div class="sidebar-logo-name">UiTM</div>
#                   <div class="sidebar-logo-sub">Kuala Terengganu</div></div>
#                 </div>""",
#             unsafe_allow_html=True,
#         )
#         for page, label, icon in pages.values():
#             st.page_link(page, label=label, icon=icon)
#         st.markdown(
#             """<div class="help-box"><div class="help-title">Need Help?</div>
#                <div class="help-text">Contact Research &amp; Industry<br>Linkages Unit (PJI)</div></div>""",
#             unsafe_allow_html=True,
#         )


# def render_topbar() -> None:
#     st.markdown(
#         f"""<div class="top-header">
#               <div class="top-header-title">PJI Digital Assistant</div>
#               <div class="top-header-right">
#                 <span class="top-action">{ICONS['help']}<small>Help</small></span>
#                 <span class="top-action">{ICONS['user']}<small>Profile</small></span>
#               </div></div>""",
#         unsafe_allow_html=True,
#     )


# def render_footer() -> None:
#     st.markdown(
#         '<div class="footer">© 2025 Research &amp; Industry Linkages Unit (PJI) | '
#         'UiTM Kuala Terengganu</div>',
#         unsafe_allow_html=True,
#     )
"""Shared layout pieces: CSS, sidebar, top bar, footer, icons."""
from __future__ import annotations

import base64
import html
from functools import lru_cache
from pathlib import Path

import streamlit as st

import auth

BASE_DIR = Path(__file__).resolve().parent


def _svg(paths: str, size: int = 24) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
            'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round">{paths}</svg>')


ICONS = {
    "file": _svg('<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/>'
                 '<path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/>'
                 '<path d="M16 17H8"/>', 30),
    "book": _svg('<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/>'
                 '<path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>', 30),
    "briefcase": _svg('<rect width="20" height="14" x="2" y="7" rx="2" ry="2"/>'
                      '<path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>', 30),
    "users": _svg('<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
                  '<circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/>'
                  '<path d="M16 3.13a4 4 0 0 1 0 7.75"/>', 30),
    "help": _svg('<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/>'
                 '<path d="M12 17h.01"/>', 22),
    "user": _svg('<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>', 22),
}


def load_css() -> None:
    css = (BASE_DIR / "assets" / "style.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


@lru_cache(maxsize=1)
def _crest_b64() -> str:
    return base64.b64encode((BASE_DIR / "static" / "images" / "uitm_crest.png").read_bytes()).decode()


def render_auth_hero() -> None:
    """Left-hand branding panel of the login / register screen."""
    st.markdown(
        f"""<div class="auth-hero">
              <img src="data:image/png;base64,{_crest_b64()}" alt="UiTM crest">
              <div class="auth-hero-title">Smart Digital<br>Assistant</div>
              <div class="auth-hero-sub">Research and Industry Linkages Unit (PJI)<br>UiTM Kuala Terengganu</div>
              <ul class="auth-points">
                <li>Research grants, funding and claims</li>
                <li>Publication guidelines and incentives</li>
                <li>Industry, community and alumni</li>
              </ul>
            </div>""",
        unsafe_allow_html=True,
    )


def render_sidebar(pages: dict, user: dict) -> None:
    """pages: {key: (st.Page, label, material_icon)} in display order."""
    with st.sidebar:
        st.markdown(
            f"""<div class="sidebar-logo">
                  <img src="data:image/png;base64,{_crest_b64()}" alt="UiTM crest">
                  <div><div class="sidebar-logo-name">UiTM</div>
                  <div class="sidebar-logo-sub">Kuala Terengganu</div></div>
                </div>""",
            unsafe_allow_html=True,
        )
        for page, label, icon in pages.values():
            st.page_link(page, label=label, icon=icon)
        st.markdown(
            """<div class="help-box"><div class="help-title">Need Help?</div>
               <div class="help-text">Contact Research &amp; Industry<br>Linkages Unit (PJI)</div></div>""",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""<div class="user-chip"><div class="user-name">{html.escape(user['name'])}</div>
                <div class="user-meta">{html.escape(user['email'])}<br>{user['role'].title()}</div></div>""",
            unsafe_allow_html=True,
        )
        if st.button("Log out", icon=":material/logout:", key="logout_btn"):
            auth.logout()
            st.rerun()


def render_topbar(user_name: str) -> None:
    st.markdown(
        f"""<div class="top-header">
              <div class="top-header-title">PJI Smart Digital Assistant Chatbot</div>
              <div class="top-header-right">
                <span class="top-hello">{html.escape(user_name)}</span>
              </div></div>""",
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    st.markdown(
        '<div class="footer">© 2025 Research &amp; Industry Linkages Unit (PJI) | '
        'UiTM Kuala Terengganu</div>',
        unsafe_allow_html=True,
    )