"""Query Processing Module (Figure 3.1, box 2): preprocessing, intent understanding, reformulation."""
from __future__ import annotations

import re

from google.genai import types

import rag
import services

_GREETING = re.compile(r"^(hi+|hello+|hey+|salam|assalamualaikum|good (morning|afternoon|evening)|"
                       r"selamat (pagi|petang|malam|tengahari))\b[\s!.,]*$", re.I)
_THANKS = re.compile(r"^(thanks?|thank you|thx|tq|terima kasih|ok(ay)?,? thanks?|ok(ay)?)\b[\s!.,]*"
                     r"(a lot|so much|very much)?[\s!.,]*$", re.I)

GREETING_REPLY = ("Hello! I'm the Smart Digital Assistant for PJI, UiTM Kuala Terengganu. "
                  "Ask me about research grants, publications, industry and community "
                  "collaboration, or alumni.")
THANKS_REPLY = "You're welcome! Let me know if you have any other questions about PJI."


def preprocess(text: str) -> str:
    """Trim and collapse whitespace."""
    return re.sub(r"\s+", " ", text).strip()


def detect_intent(text: str) -> str:
    """'greeting', 'thanks' or 'question' (anything that should go to retrieval)."""
    if _GREETING.match(text):
        return "greeting"
    if _THANKS.match(text):
        return "thanks"
    return "question"


def reformulate(messages: list[dict]) -> str:
    """Rewrite a follow-up ('What documents are required?') into a standalone search query using
    the recent conversation. Falls back to simple concatenation if the LLM call fails."""
    users = [m for m in messages if m["role"] == "user"]
    latest = preprocess(users[-1]["content"])
    if len(users) == 1:
        return latest                                       # first question is already standalone
    history = "\n".join(f"{m['role'].upper()}: {m['content'][:300]}" for m in messages[-5:-1])
    prompt = ("Rewrite the user's latest question as one standalone search query that includes any "
              "topic mentioned earlier in the conversation. Keep the user's language. "
              "Output only the query.\n\n"
              f"CONVERSATION:\n{history}\n\nLATEST QUESTION: {latest}\n\nSTANDALONE QUERY:")
    try:
        resp = services.get_client().models.generate_content(
            model=services.MODEL_NAME, contents=prompt,
            config=types.GenerateContentConfig(temperature=0))
        return preprocess(resp.text or "") or rag.build_query(messages)
    except Exception:
        return rag.build_query(messages)
