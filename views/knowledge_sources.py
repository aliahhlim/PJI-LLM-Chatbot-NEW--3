# import re

# import streamlit as st

# import auth
# import db
# import rag
# import services

# st.markdown('<div class="page-title">Knowledge Sources</div>', unsafe_allow_html=True)
# me = auth.current_user()

# if me["role"] != "admin":
#     st.error("This page is only for administrators.")
# else:
#     st.caption("Documents the assistant searches before answering. Add a document below, then press "
#                "**Rebuild index** so the chatbot can search it.")

#     docs = services.load_knowledge_base()
#     services.sync_knowledge_documents()          # keeps the knowledge_documents table up to date
#     categories = sorted({d["category"] for d in docs})
#     n_chunks = sum(len(rag.chunk_document(d)) for d in docs)

#     c1, c2, c3 = st.columns(3)
#     c1.metric("Documents", len(docs))
#     c2.metric("Categories", len(categories))
#     c3.metric("Chunks in vector database", n_chunks)

#     if st.button("Rebuild index", icon=":material/refresh:"):
#         try:
#             rag.rebuild_index()
#             rag.get_index()
#             st.success("Index rebuilt.")
#         except Exception as exc:
#             st.error(f"Could not build the index: {exc}")

#     with st.expander("Add a document", icon=":material/upload_file:"):
#         with st.form("upload_form", clear_on_submit=True):
#             category = st.selectbox("Category", categories + ["(new category)"])
#             new_cat = st.text_input("New category name (only if you chose '(new category)')")
#             upload = st.file_uploader("Document (.md, .txt or .pdf)", type=["md", "txt", "pdf"])
#             added = st.form_submit_button("Add document", type="primary")
#         if added:
#             cat = re.sub(r"[^a-z0-9_]+", "_",
#                          (new_cat if category == "(new category)" else category).strip().lower()).strip("_")
#             if not upload or not cat:
#                 st.error("Choose a file and a category.")
#             else:
#                 filename = re.sub(r"[^A-Za-z0-9._-]+", "_", upload.name.replace("\\", "/").split("/")[-1])[-150:]
#                 target = services.KB_DIR / cat
#                 target.mkdir(parents=True, exist_ok=True)
#                 (target / filename).write_bytes(upload.getvalue())
#                 services.load_knowledge_base.clear()
#                 services.sync_knowledge_documents(uploaded_by=me["id"])
#                 st.success(f"Saved {cat}/{filename}. Now press Rebuild index.")

#     with st.expander("Test retrieval (see which chunks the assistant would use)", icon=":material/search:"):
#         test_q = st.text_input("Try a question", placeholder="e.g. What is the maximum PYPA amount?")
#         if test_q:
#             try:
#                 for r in rag.retrieve(test_q):
#                     used = "used" if r["score"] >= rag.MIN_SCORE else "below threshold"
#                     st.markdown(f"**{r['score']:.2f}** ({used}) · {r['title']} › {r['section']}")
#                     st.caption(r["text"][:300].replace("\n", " ") + "...")
#             except Exception as exc:
#                 st.error(f"Retrieval failed: {exc}")

#     with st.expander("Document register (from the database)", icon=":material/table:"):
#         st.dataframe(db.list_documents(), hide_index=True)

#     for cat in categories:
#         st.markdown(f'<div class="panel-day">{cat.replace("_", " ").title()}</div>', unsafe_allow_html=True)
#         for d in (x for x in docs if x["category"] == cat):
#             with st.expander(f"{d['name']}  ·  {len(rag.chunk_document(d))} chunks", icon=":material/description:"):
#                 st.text(d["text"][:3000] + ("\n…" if len(d["text"]) > 3000 else ""))

import re

import streamlit as st

import auth
import db
import rag
import services

def delete_document(category: str, name: str) -> None:
    """Remove the file, then update the search index and the document register."""
    folder = services.KB_DIR / category
    path = folder / name
    if not path.exists():                       # files placed directly in knowledge_base/
        path = services.KB_DIR / name
    try:
        path.unlink()
        if folder.exists() and not any(folder.iterdir()):
            folder.rmdir()                      # drop an empty category
        rag.rebuild_index()
        rag.get_index()
        services.sync_knowledge_documents()
    except Exception as exc:
        st.error(f"Could not delete {name}: {exc}")
        return
    st.rerun()


st.markdown('<div class="page-title">Knowledge Sources</div>', unsafe_allow_html=True)
me = auth.current_user()

if me["role"] != "admin":
    st.error("This page is only for administrators.")
else:
    st.caption("Documents the assistant searches before answering. Add a document below, then press "
               "**Rebuild index** so the chatbot can search it.")

    docs = services.load_knowledge_base()
    services.sync_knowledge_documents()          # keeps the knowledge_documents table up to date
    categories = sorted({d["category"] for d in docs})
    n_chunks = sum(len(rag.chunk_document(d)) for d in docs)

    c1, c2, c3 = st.columns(3)
    c1.metric("Documents", len(docs))
    c2.metric("Categories", len(categories))
    c3.metric("Chunks in vector database", n_chunks)

    if st.button("Rebuild index", icon=":material/refresh:"):
        try:
            rag.rebuild_index()
            rag.get_index()
            st.success("Index rebuilt.")
        except Exception as exc:
            st.error(f"Could not build the index: {exc}")

    with st.expander("Add a document", icon=":material/upload_file:"):
        with st.form("upload_form", clear_on_submit=True):
            category = st.selectbox("Category", categories + ["(new category)"])
            new_cat = st.text_input("New category name (only if you chose '(new category)')")
            upload = st.file_uploader("Document (.md, .txt or .pdf)", type=["md", "txt", "pdf"])
            added = st.form_submit_button("Add document", type="primary")
        if added:
            cat = re.sub(r"[^a-z0-9_]+", "_",
                         (new_cat if category == "(new category)" else category).strip().lower()).strip("_")
            if not upload or not cat:
                st.error("Choose a file and a category.")
            else:
                filename = re.sub(r"[^A-Za-z0-9._-]+", "_", upload.name.replace("\\", "/").split("/")[-1])[-150:]
                target = services.KB_DIR / cat
                target.mkdir(parents=True, exist_ok=True)
                (target / filename).write_bytes(upload.getvalue())
                services.load_knowledge_base.clear()
                services.sync_knowledge_documents(uploaded_by=me["id"])
                st.success(f"Saved {cat}/{filename}. Now press Rebuild index.")

    with st.expander("Test retrieval (see which chunks the assistant would use)", icon=":material/search:"):
        test_q = st.text_input("Try a question", placeholder="e.g. What is the maximum PYPA amount?")
        if test_q:
            try:
                for r in rag.retrieve(test_q):
                    used = "used" if r["score"] >= rag.MIN_SCORE else "below threshold"
                    st.markdown(f"**{r['score']:.2f}** ({used}) · {r['title']} › {r['section']}")
                    st.caption(r["text"][:300].replace("\n", " ") + "...")
            except Exception as exc:
                st.error(f"Retrieval failed: {exc}")

    with st.expander("Document register (from the database)", icon=":material/table:"):
        st.dataframe(db.list_documents(), hide_index=True)

    for cat in categories:
        st.markdown(f'<div class="panel-day">{cat.replace("_", " ").title()}</div>', unsafe_allow_html=True)
        for d in (x for x in docs if x["category"] == cat):
            with st.expander(f"{d['name']}  ·  {len(rag.chunk_document(d))} chunks", icon=":material/description:"):
                st.text(d["text"][:3000] + ("\n…" if len(d["text"]) > 3000 else ""))
                with st.popover("Delete document", icon=":material/delete:"):
                    st.write(f"Delete **{d['name']}**? This cannot be undone here.")
                    if st.button("Yes, delete", key=f"del_{cat}_{d['name']}", type="primary"):
                        delete_document(cat, d["name"])