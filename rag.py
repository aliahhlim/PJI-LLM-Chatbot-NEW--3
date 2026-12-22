# """Retrieval-Augmented Generation: chunking -> Gemini embeddings -> ChromaDB -> top-k search.

# Flow per question (see services.generate_response):
#   1. query.py        preprocess, detect intent, reformulate follow-ups
#   2. retrieve()      embed the query, similarity-search ChromaDB, return the best chunks
#   3. services        sends ONLY those chunks (+ history) to Gemini, or a fallback if none
# """
# from __future__ import annotations

# import hashlib
# import re
# import shutil

# import numpy as np
# import streamlit as st
# from google.genai import types

# import services

# EMBED_MODEL = "gemini-embedding-001"
# EMBED_DIM = 768            # smaller vectors = smaller index, quality stays high
# TOP_K = 5                  # chunks sent to the LLM per question
# MIN_SCORE = 0.35           # cosine similarity below this is treated as "not relevant"
# MAX_CHUNK_CHARS = 1400
# CHROMA_DIR = services.BASE_DIR / "data" / "chroma"
# COLLECTION = "pji_knowledge_base"


# # ------------------------------------------------------------------ chunking
# def _split_long(text: str) -> list[str]:
#     if len(text) <= MAX_CHUNK_CHARS:
#         return [text]
#     parts, cur = [], ""
#     for line in text.split("\n"):
#         if cur and len(cur) + len(line) + 1 > MAX_CHUNK_CHARS:
#             parts.append(cur.strip())
#             cur = ""
#         cur += line + "\n"
#     if cur.strip():
#         parts.append(cur.strip())
#     return parts


# def chunk_document(doc: dict) -> list[dict]:
#     """One chunk per '## section' (long sections are split further).
#     Every chunk repeats the document title so it still makes sense on its own."""
#     text = doc["text"].strip()
#     m = re.match(r"#\s+(.+)", text)
#     title = m.group(1).strip() if m else doc["name"]
#     chunks = []
#     for i, section in enumerate(re.split(r"\n(?=## )", text)):
#         section = section.strip()
#         if not section:
#             continue
#         first = section.split("\n", 1)[0]
#         heading = "Overview" if i == 0 else first.lstrip("# ").strip()
#         for part in _split_long(section):
#             chunks.append({
#                 "title": title, "section": heading, "category": doc["category"],
#                 "file": doc["name"], "text": part,
#                 "embed_text": f"{title} - {heading}\n{part}",
#             })
#     return chunks


# # ---------------------------------------------------------------- embeddings
# def _embed(texts: list[str], task_type: str) -> np.ndarray:
#     client, out = services.get_client(), []
#     for i in range(0, len(texts), 50):                      # API batch limit
#         resp = client.models.embed_content(
#             model=EMBED_MODEL, contents=texts[i:i + 50],
#             config=types.EmbedContentConfig(task_type=task_type, output_dimensionality=EMBED_DIM),
#         )
#         out += [e.values for e in resp.embeddings]
#     vecs = np.array(out, dtype=np.float32)
#     return vecs / (np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-9)   # unit length -> dot = cosine


# @st.cache_resource(show_spinner="Building the knowledge index (only when documents change)...")
# def get_index():
#     """Open (or build) the ChromaDB collection that holds every chunk's embedding.
#     Embeddings are only recomputed when the knowledge base files change."""
#     import chromadb

#     chunks = [c for d in services.load_knowledge_base() for c in chunk_document(d)]
#     key = hashlib.sha256(
#         (EMBED_MODEL + str(EMBED_DIM) + "\x00".join(c["embed_text"] for c in chunks)).encode()
#     ).hexdigest()
#     CHROMA_DIR.mkdir(parents=True, exist_ok=True)
#     key_file = CHROMA_DIR / "kb_hash.txt"
#     client = chromadb.PersistentClient(path=str(CHROMA_DIR))

#     existing = [c.name if hasattr(c, "name") else c for c in client.list_collections()]
#     if COLLECTION in existing:
#         collection = client.get_collection(COLLECTION)
#         if key_file.exists() and key_file.read_text() == key and collection.count() == len(chunks):
#             return collection                              # nothing changed: reuse stored vectors
#         client.delete_collection(COLLECTION)

#     collection = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})
#     vectors = _embed([c["embed_text"] for c in chunks], "RETRIEVAL_DOCUMENT")
#     for i in range(0, len(chunks), 100):                   # add in batches
#         batch = chunks[i:i + 100]
#         collection.add(
#             ids=[f"chunk-{i + j}" for j in range(len(batch))],
#             documents=[c["text"] for c in batch],
#             embeddings=vectors[i:i + 100].tolist(),
#             metadatas=[{"title": c["title"], "section": c["section"],
#                         "category": c["category"], "file": c["file"]} for c in batch],
#         )
#     key_file.write_text(key)
#     return collection


# def rebuild_index() -> None:
#     """Call after adding/editing knowledge base files."""
#     shutil.rmtree(CHROMA_DIR, ignore_errors=True)
#     services.load_knowledge_base.clear()
#     get_index.clear()


# def index_size() -> int:
#     return get_index().count()


# # ------------------------------------------------------------------ retrieval
# def build_query(messages: list[dict]) -> str:
#     """Simple fallback: a short follow-up is searched together with the previous question."""
#     users = [m["content"] for m in messages if m["role"] == "user"]
#     query = users[-1]
#     if len(query) < 80 and len(users) > 1:
#         query = users[-2] + "\n" + query
#     return query


# def retrieve(query: str, k: int = TOP_K) -> list[dict]:
#     """Embed the query and ask ChromaDB for the k most similar chunks.
#     Chroma returns cosine DISTANCE, so similarity = 1 - distance."""
#     collection = get_index()
#     qvec = _embed([query], "RETRIEVAL_QUERY")[0].tolist()
#     res = collection.query(query_embeddings=[qvec], n_results=min(k, collection.count()),
#                            include=["documents", "metadatas", "distances"])
#     return [{**meta, "text": doc, "score": 1.0 - dist}
#             for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])]


# def relevant(results: list[dict]) -> list[dict]:
#     return [r for r in results if r["score"] >= MIN_SCORE]

"""Retrieval-Augmented Generation: chunking -> Gemini embeddings -> ChromaDB -> top-k search.

Flow per question (see services.generate_response):
  1. query.py        preprocess, detect intent, reformulate follow-ups
  2. retrieve()      embed the query, similarity-search ChromaDB, return the best chunks
  3. services        sends ONLY those chunks (+ history) to Gemini, or a fallback if none
"""
from __future__ import annotations

import hashlib
import re
import shutil
import time

import numpy as np
import streamlit as st
from google.genai import types

import services

EMBED_MODEL = "gemini-embedding-001"
EMBED_DIM = 768            # smaller vectors = smaller index, quality stays high
TOP_K = 5                  # chunks sent to the LLM per question
MIN_SCORE = 0.35           # cosine similarity below this is treated as "not relevant"
MAX_CHUNK_CHARS = 1400
EMBED_BATCH = 20           # texts per API call while building the index
EMBED_PAUSE = 15           # seconds between batches -> ~80 texts/min (free tier limit is 100/min)
EMBED_RETRIES = 5
CHROMA_DIR = services.BASE_DIR / "data" / "chroma"
COLLECTION = "pji_knowledge_base"


# ------------------------------------------------------------------ chunking
def _split_long(text: str) -> list[str]:
    if len(text) <= MAX_CHUNK_CHARS:
        return [text]
    parts, cur = [], ""
    for line in text.split("\n"):
        if cur and len(cur) + len(line) + 1 > MAX_CHUNK_CHARS:
            parts.append(cur.strip())
            cur = ""
        cur += line + "\n"
    if cur.strip():
        parts.append(cur.strip())
    return parts


def chunk_document(doc: dict) -> list[dict]:
    """One chunk per '## section' (long sections are split further).
    Every chunk repeats the document title so it still makes sense on its own."""
    text = doc["text"].strip()
    m = re.match(r"#\s+(.+)", text)
    title = m.group(1).strip() if m else doc["name"]
    chunks = []
    for i, section in enumerate(re.split(r"\n(?=## )", text)):
        section = section.strip()
        if not section:
            continue
        first = section.split("\n", 1)[0]
        heading = "Overview" if i == 0 else first.lstrip("# ").strip()
        for part in _split_long(section):
            chunks.append({
                "title": title, "section": heading, "category": doc["category"],
                "file": doc["name"], "text": part,
                "embed_text": f"{title} - {heading}\n{part}",
            })
    return chunks


# ---------------------------------------------------------------- embeddings
def _retry_delay(exc: Exception) -> float:
    """Google's 429 message says 'Please retry in 19.1s'; use that, else wait 30s."""
    m = re.search(r"retry in ([0-9.]+)s", str(exc))
    return float(m.group(1)) + 2 if m else 30.0


def _embed_batch(client, batch: list[str], task_type: str) -> list:
    for attempt in range(EMBED_RETRIES):
        try:
            resp = client.models.embed_content(
                model=EMBED_MODEL, contents=batch,
                config=types.EmbedContentConfig(task_type=task_type, output_dimensionality=EMBED_DIM),
            )
            return [e.values for e in resp.embeddings]
        except Exception as exc:
            rate_limited = "429" in str(exc) or "RESOURCE_EXHAUSTED" in str(exc)
            if rate_limited and attempt < EMBED_RETRIES - 1:
                time.sleep(_retry_delay(exc))               # wait as Google asks, then try again
                continue
            raise


def _embed(texts: list[str], task_type: str) -> np.ndarray:
    client, out = services.get_client(), []
    for i in range(0, len(texts), EMBED_BATCH):
        out += _embed_batch(client, texts[i:i + EMBED_BATCH], task_type)
        if len(texts) > EMBED_BATCH and i + EMBED_BATCH < len(texts):
            time.sleep(EMBED_PAUSE)                         # stay under the free-tier per-minute limit
    vecs = np.array(out, dtype=np.float32)
    return vecs / (np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-9)   # unit length -> dot = cosine


@st.cache_resource(show_spinner="Building the knowledge index (about 1-2 minutes, only when documents change)...")
def get_index():
    """Open (or build) the ChromaDB collection that holds every chunk's embedding.
    Embeddings are only recomputed when the knowledge base files change."""
    import chromadb

    chunks = [c for d in services.load_knowledge_base() for c in chunk_document(d)]
    key = hashlib.sha256(
        (EMBED_MODEL + str(EMBED_DIM) + "\x00".join(c["embed_text"] for c in chunks)).encode()
    ).hexdigest()
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    key_file = CHROMA_DIR / "kb_hash.txt"
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))

    existing = [c.name if hasattr(c, "name") else c for c in client.list_collections()]
    if COLLECTION in existing:
        collection = client.get_collection(COLLECTION)
        if key_file.exists() and key_file.read_text() == key and collection.count() == len(chunks):
            return collection                              # nothing changed: reuse stored vectors
        client.delete_collection(COLLECTION)

    collection = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})
    vectors = _embed([c["embed_text"] for c in chunks], "RETRIEVAL_DOCUMENT")
    for i in range(0, len(chunks), 100):                   # add in batches
        batch = chunks[i:i + 100]
        collection.add(
            ids=[f"chunk-{i + j}" for j in range(len(batch))],
            documents=[c["text"] for c in batch],
            embeddings=vectors[i:i + 100].tolist(),
            metadatas=[{"title": c["title"], "section": c["section"],
                        "category": c["category"], "file": c["file"]} for c in batch],
        )
    key_file.write_text(key)
    return collection


def rebuild_index() -> None:
    """Call after adding/editing knowledge base files."""
    shutil.rmtree(CHROMA_DIR, ignore_errors=True)
    services.load_knowledge_base.clear()
    get_index.clear()


def index_size() -> int:
    return get_index().count()


# ------------------------------------------------------------------ retrieval
def build_query(messages: list[dict]) -> str:
    """Simple fallback: a short follow-up is searched together with the previous question."""
    users = [m["content"] for m in messages if m["role"] == "user"]
    query = users[-1]
    if len(query) < 80 and len(users) > 1:
        query = users[-2] + "\n" + query
    return query


def retrieve(query: str, k: int = TOP_K) -> list[dict]:
    """Embed the query and ask ChromaDB for the k most similar chunks.
    Chroma returns cosine DISTANCE, so similarity = 1 - distance."""
    collection = get_index()
    qvec = _embed([query], "RETRIEVAL_QUERY")[0].tolist()
    res = collection.query(query_embeddings=[qvec], n_results=min(k, collection.count()),
                           include=["documents", "metadatas", "distances"])
    return [{**meta, "text": doc, "score": 1.0 - dist}
            for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])]


def relevant(results: list[dict]) -> list[dict]:
    return [r for r in results if r["score"] >= MIN_SCORE]
