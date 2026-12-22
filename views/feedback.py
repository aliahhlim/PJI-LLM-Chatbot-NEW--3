import csv
from datetime import datetime

import streamlit as st

import services

st.markdown('<div class="page-title">Feedback</div>', unsafe_allow_html=True)
st.caption("Tell us how the Smart Digital Assistant can be improved.")

FILE = services.BASE_DIR / "data" / "feedback.csv"

with st.form("feedback_form", clear_on_submit=True):
    rating = st.radio("How would you rate your experience?", [1, 2, 3, 4, 5], index=3, horizontal=True,
                      format_func=lambda n: "★" * n)
    topic = st.selectbox("What is your feedback about?",
                         ["Answer quality", "Ease of use", "Missing information", "Bug / error", "Other"])
    comment = st.text_area("Comments", placeholder="Write your feedback here...", height=120)
    sent = st.form_submit_button("Submit feedback", type="primary", icon=":material/send:")

if sent:
    FILE.parent.mkdir(exist_ok=True)
    new_file = not FILE.exists()
    with FILE.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["timestamp", "rating", "topic", "comment"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), rating, topic, comment.strip()])
    st.success("Thank you! Your feedback has been recorded.")
