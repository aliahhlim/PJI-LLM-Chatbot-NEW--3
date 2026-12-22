import json

import streamlit as st

import services

st.markdown('<div class="page-title">Announcements</div>', unsafe_allow_html=True)

path = services.BASE_DIR / "data" / "announcements.json"
items = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []

if not items:
    st.info("No announcements at the moment.")
for item in sorted(items, key=lambda i: i.get("date", ""), reverse=True):
    with st.container(border=True):
        st.markdown(f'<span class="tag">{item.get("tag", "General")}</span> '
                    f'<span class="muted">{item.get("date", "")}</span>', unsafe_allow_html=True)
        st.markdown(f"**{item['title']}**")
        st.write(item.get("body", ""))
