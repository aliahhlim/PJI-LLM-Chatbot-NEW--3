import streamlit as st

import services
import ui

TOPICS = [
    ("industry", "briefcase", "Industry & Community",
     "Collaboration, MoU, programs and community engagement opportunities.",
     "How can industry collaborate with UiTM Kuala Terengganu?"),
    ("research", "file", "Research Management",
     "Information on research grants, funding opportunities, policies and procedures.",
     "How do I apply for a research grant?"),
    ("publication", "book", "Publication",
     "Guidelines, procedures and support for journal, proceeding and other publications.",
     "What is the process for publishing in a journal?"),
    
    ("alumni", "users", "Alumni",
     "Alumni services, programs and networking opportunities.",
     "What services are available for alumni?"),
]


def start_chat(prompt: str) -> None:
    services.new_chat()
    st.session_state.pending_prompt = prompt
    st.session_state.keep_chat = True
    st.switch_page("views/new_chat.py")


st.markdown(
    """<div class="welcome-section">
         <div class="welcome-title">Welcome to PJI Digital Assistant</div>
         <p class="welcome-description">Your AI-powered assistant for Research and Industry Linkages.<br>
         Ask me anything about grants, publications, industry collaboration,<br>alumni, and more.</p>
       </div>""",
    unsafe_allow_html=True,
)

cols = st.columns(4, gap="medium")
for col, (key, icon, title, desc, sample) in zip(cols, TOPICS):
    with col, st.container(key=f"card_{key}"):
        st.markdown(
            f"""<div class="card-icon {key}-icon">{ui.ICONS[icon]}</div>
                <div class="card-title">{title}</div>
                <div class="card-description">{desc}</div>""",
            unsafe_allow_html=True,
        )
        if st.button("Ask about this", key=f"ask_{key}", type="tertiary", icon=":material/arrow_forward:"):
            start_chat(sample)

with st.form("home_form", clear_on_submit=True, border=False):
    text = st.text_area("Your question", placeholder="Type your question here...",
                        height=90, label_visibility="collapsed")
    sent = st.form_submit_button("Send", icon=":material/send:")

if sent and text.strip():
    start_chat(text.strip())

st.markdown('<div class="disclaimer">Smart Assistant can make mistakes. '
            'Please verify important information.</div>', unsafe_allow_html=True)
