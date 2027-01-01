import streamlit as st

st.markdown('<div class="page-title">About</div>', unsafe_allow_html=True)

st.markdown(
    """
The **PJI Smart Digital Assistant** is an AI-powered chatbot for the **Research and Industry Linkages Unit (PJI)**,
UiTM Kuala Terengganu. It gives staff, students, alumni and industry partners quick answers about:

- **Industry & community**: collaboration, MoU, programmes and engagement
- **Research management**: grants, funding opportunities, policies and procedures
- **Publication**: guidelines and support for journal, proceeding and other publications
- **Alumni**: services, programmes and networking
"""
)
with st.container(border=True):
    st.markdown("**MISSION AND VISION**")
    st.write("Mission")
    st.write("<b>Enhancing the competence, knowledge, and expertise of the Bumiputera community—" \
    "through research and writing, entrepreneurship, community and international networking, and " \
    "innovation—grounded in noble values ​​and professional ethics, in a planned and comprehensive manner.</b>")
    st.write("Vision")
    st.write("<b>To serve as a hub for enhancing the professionalism of staff, students, and alumni through the transformation of their personal identity—grounded in scholarship, entrepreneurship, community engagement, and innovation—in alignment with the university’s goal of producing individuals who are excellent, illustrious, and distinguished.</b>")

with st.container(border=True):
    st.markdown("**How it works**")
    st.write("Your question is sent to a large language model (Google Gemini) together with the documents "
             "in the Knowledge Sources page, so answers are grounded in PJI information where available.")

with st.container(border=True):
    st.markdown("**Please note**")
    st.write("The assistant can make mistakes. Always verify important information, such as deadlines "
             "and requirements, with PJI directly.")
