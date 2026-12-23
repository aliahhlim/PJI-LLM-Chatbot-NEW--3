# import csv
# from datetime import datetime

# import streamlit as st

# import services

# st.markdown('<div class="page-title">Feedback</div>', unsafe_allow_html=True)
# st.caption("Tell us how the Smart Digital Assistant can be improved.")

# FILE = services.BASE_DIR / "data" / "feedback.csv"

# with st.form("feedback_form", clear_on_submit=True):
#     rating = st.radio("How would you rate your experience?", [1, 2, 3, 4, 5], index=3, horizontal=True,
#                       format_func=lambda n: "★" * n)
#     topic = st.selectbox("What is your feedback about?",
#                          ["Answer quality", "Ease of use", "Missing information", "Bug / error", "Other"])
#     comment = st.text_area("Comments", placeholder="Write your feedback here...", height=120)
#     sent = st.form_submit_button("Submit feedback", type="primary", icon=":material/send:")

# if sent:
#     FILE.parent.mkdir(exist_ok=True)
#     new_file = not FILE.exists()
#     with FILE.open("a", newline="", encoding="utf-8") as f:
#         w = csv.writer(f)
#         if new_file:
#             w.writerow(["timestamp", "rating", "topic", "comment"])
#         w.writerow([datetime.now().isoformat(timespec="seconds"), rating, topic, comment.strip()])
#     st.success("Thank you! Your feedback has been recorded.")
import streamlit as st

import auth
import db

me = auth.current_user()

if me["role"] == "admin":
    # ------------------------------------------------ admin: satisfaction report (view only)
    st.markdown('<div class="page-title">Feedback Report</div>', unsafe_allow_html=True)
    st.caption("User satisfaction based on the feedback and ratings received.")

    dist = db.rating_distribution()
    total = sum(dist.values())
    summary = db.system_summary()
    satisfied = (dist[4] + dist[5]) / total * 100 if total else 0
    thumbs = summary["thumbs_up"] + summary["thumbs_down"]

    a, b, c, d = st.columns(4)
    a.metric("Responses", total)
    b.metric("Average rating", f"{summary['avg_rating']:.2f} / 5" if summary["avg_rating"] else "-")
    c.metric("Satisfied (4-5 stars)", f"{satisfied:.0f}%" if total else "-")
    d.metric("Answers marked helpful", f"{summary['thumbs_up'] / thumbs * 100:.0f}%" if thumbs else "-")

    if total:
        st.markdown('<div class="panel-day">Ratings by star level</div>', unsafe_allow_html=True)
        st.bar_chart({"Responses": {f"{i} star": dist[i] for i in range(1, 6)}})

        st.markdown('<div class="panel-day">Average rating by topic</div>', unsafe_allow_html=True)
        st.dataframe(db.feedback_by_category(), hide_index=True)

        st.markdown('<div class="panel-day">All feedback received</div>', unsafe_allow_html=True)
        st.dataframe(db.list_feedback(), hide_index=True)
    else:
        st.info("No feedback has been received yet.")
else:
    # ------------------------------------------------ lecturers: give feedback
    st.markdown('<div class="page-title">Feedback</div>', unsafe_allow_html=True)
    st.caption("Tell us how the Smart Digital Assistant can be improved. "
               "You can also rate individual answers with the thumbs under each reply in a chat.")

    with st.form("feedback_form", clear_on_submit=True):
        rating = st.radio("How would you rate your experience?", [1, 2, 3, 4, 5], index=3, horizontal=True,
                          format_func=lambda n: "★" * n)
        topic = st.selectbox("What is your feedback about?",
                             ["Answer quality", "Ease of use", "Missing information", "Bug / error", "Other"])
        comment = st.text_area("Comments", placeholder="Write your feedback here...", height=120)
        sent = st.form_submit_button("Submit feedback", type="primary", icon=":material/send:")

    if sent:
        db.add_feedback(me["id"], rating, topic, comment.strip())
        st.success("Thank you! Your feedback has been recorded.")