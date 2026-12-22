import streamlit as st

import rag
import services

st.markdown('<div class="page-title">Knowledge Sources</div>', unsafe_allow_html=True)
st.caption("Documents the assistant searches before answering. Add .txt, .md or .pdf files to "
           "`knowledge_base/<category>/`, then press **Rebuild index**.")

docs = services.load_knowledge_base()
if not docs:
    st.info("No documents found in the knowledge_base folder yet.")
else:
    categories = sorted({d["category"] for d in docs})
    n_chunks = sum(len(rag.chunk_document(d)) for d in docs)   # chunks that go into ChromaDB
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

    for cat in categories:
        st.markdown(f'<div class="panel-day">{cat.replace("_", " ").title()}</div>', unsafe_allow_html=True)
        for d in (x for x in docs if x["category"] == cat):
            with st.expander(d["name"], icon=":material/description:"):
                st.text(d["text"][:3000] + ("\n…" if len(d["text"]) > 3000 else ""))
