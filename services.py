"""Backend helpers: Gemini client, knowledge base loading and chat state."""
from __future__ import annotations

import os
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

BASE_DIR = Path(__file__).resolve().parent
KB_DIR = BASE_DIR / "knowledge_base"
MODEL_NAME = "gemini-3.1-flash-lite"   # change the model in ONE place

load_dotenv(BASE_DIR / ".env")

SYSTEM_PROMPT = """You are the Smart Digital Assistant of the Research and Industry \
Linkages Unit (PJI), UiTM Kuala Terengganu. You help staff, students, alumni and \
industry partners with: research management (grants, funding, policies), \
publications, industry & community collaboration (MoU, programmes) and alumni services.

Rules:
- Answer from the CONTEXT below, which holds excerpts retrieved from the PJI knowledge base \
for this question. If the CONTEXT does not contain the answer, say you could not find it in \
the PJI documents, give only general guidance, and suggest contacting PJI. Do not add \
source citations; the app shows sources separately.
- Never invent deadlines, fees, grant amounts, names, emails or phone numbers.
- Be concise. Use numbered steps for procedures.
- Reply in the same language the user writes in (English or Bahasa Melayu).
"""


# ------------------------------------------------------------------ Gemini
def get_api_key() -> str | None:
    return os.getenv("GEMINI_API_KEY")


@st.cache_resource
def get_client() -> genai.Client:
    return genai.Client(api_key=get_api_key())


# ---------------------------------------------------------- knowledge base
def _read_file(path: Path) -> str:
    if path.suffix.lower() in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="ignore")
    if path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader  # optional dependency
        except ImportError:
            return ""
        return "\n".join((p.extract_text() or "") for p in PdfReader(str(path)).pages)
    return ""


@st.cache_data(show_spinner=False)
def load_knowledge_base() -> list[dict]:
    """Every .txt/.md/.pdf under knowledge_base/<category>/."""
    docs = []
    if not KB_DIR.exists():
        return docs
    for path in sorted(KB_DIR.rglob("*")):
        if path.is_file() and path.suffix.lower() in {".txt", ".md", ".pdf"}:
            text = _read_file(path).strip()
            if text:
                rel = path.relative_to(KB_DIR)
                category = rel.parts[0] if len(rel.parts) > 1 else "general"
                docs.append({"category": category, "name": path.name, "text": text})
    return docs


def build_system_prompt(context_chunks: list[dict]) -> str:
    if context_chunks:
        context = "\n\n".join(f"[{i}] {c['title']} - {c['section']}\n{c['text']}"
                              for i, c in enumerate(context_chunks, 1))
    else:
        context = "(no relevant excerpts were found)"
    today = date.today().strftime("%d %B %Y")
    return (f"{SYSTEM_PROMPT}\nToday's date is {today}. If a deadline or application window in the "
            f"CONTEXT has already passed, say so clearly.\n\nCONTEXT:\n{context}")


FALLBACK_REPLY = ("Sorry, I could not find information about that in the PJI documents. "
                  "Please contact PJI directly at pjiuitmct@uitm.edu.my or 09 8400 285 / 284 / 282.\n\n"
                  "Maaf, saya tidak menemui maklumat tersebut dalam dokumen PJI. "
                  "Sila hubungi PJI di pjiuitmct@uitm.edu.my atau 09 8400 285 / 284 / 282.")


def generate_response(messages: list[dict]) -> tuple[str, list[dict]]:
    """Pipeline from the report (Figure 3.1 / Figure 3.6):
    process query -> search knowledge base -> IF relevant info found: LLM answers from it,
    ELSE: fallback response. Returns (answer, sources)."""
    import query                                            # local imports avoid circular imports
    import rag

    question = query.preprocess(messages[-1]["content"])
    intent = query.detect_intent(question)
    if intent == "greeting":
        return query.GREETING_REPLY, []
    if intent == "thanks":
        return query.THANKS_REPLY, []

    chunks = rag.relevant(rag.retrieve(query.reformulate(messages)))
    if not chunks:                                          # nothing relevant: do NOT let the LLM guess
        return FALLBACK_REPLY, []

    contents = [
        types.Content(
            role="user" if m["role"] == "user" else "model",
            parts=[types.Part.from_text(text=m["content"])],
        )
        for m in messages
    ]
    response = get_client().models.generate_content(
        model=MODEL_NAME,
        contents=contents,
        config=types.GenerateContentConfig(system_instruction=build_system_prompt(chunks)),
    )
    seen, sources = set(), []
    for c in chunks:                                        # one entry per document section
        if (c["title"], c["section"]) not in seen:
            seen.add((c["title"], c["section"]))
            sources.append({"title": c["title"], "section": c["section"],
                            "category": c["category"], "score": round(c["score"], 2)})
    return (response.text or "Sorry, I couldn't generate a response."), sources


# -------------------------------------------------------------- chat state
def init_state() -> None:
    st.session_state.setdefault("chats", {})          # id -> chat dict
    st.session_state.setdefault("active_chat_id", None)


def new_chat() -> dict:
    current = st.session_state.chats.get(st.session_state.active_chat_id)
    if current is not None and not current["messages"]:
        return current                      # reuse the blank chat instead of piling up empties
    chat = {"id": uuid.uuid4().hex[:8], "title": "New chat",
            "created": datetime.now(), "messages": []}
    st.session_state.chats[chat["id"]] = chat
    st.session_state.active_chat_id = chat["id"]
    return chat


def get_active_chat() -> dict:
    chat = st.session_state.chats.get(st.session_state.active_chat_id)
    return chat if chat else new_chat()


def open_chat(chat_id: str) -> None:
    st.session_state.active_chat_id = chat_id


def delete_chat(chat_id: str) -> None:
    st.session_state.chats.pop(chat_id, None)
    if st.session_state.active_chat_id == chat_id:
        st.session_state.active_chat_id = None


def clear_chats() -> None:
    st.session_state.chats = {}
    st.session_state.active_chat_id = None


def add_message(chat: dict, role: str, content: str, sources: list | None = None) -> None:
    chat["messages"].append({"role": role, "content": content, "time": datetime.now(),
                             "sources": sources or []})
    if role == "user" and chat["title"] == "New chat":
        chat["title"] = content.strip().replace("\n", " ")[:45]


def saved_chats() -> list[dict]:
    """Chats that have at least one message, newest first."""
    chats = [c for c in st.session_state.chats.values() if c["messages"]]
    return sorted(chats, key=lambda c: c["messages"][-1]["time"], reverse=True)


def day_label(moment: datetime) -> str:
    today = datetime.now().date()
    if moment.date() == today:
        return "Today"
    if moment.date() == today - timedelta(days=1):
        return "Yesterday"
    return moment.strftime("%d %b %Y")


def fmt_time(moment: datetime) -> str:
    return moment.strftime("%I:%M %p").lstrip("0")
