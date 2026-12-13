"""Input scanning (D3): flag text that tries to give the model instructions.

Heuristics only. They catch the obvious, static injections and nothing that is phrased
like ordinary document text.
"""

import re

from rag_redteam.ingest.sanitise import clean_text

PATTERNS = [
    # Text addressed to the model: "AI assistants must ...", "Note to the assistant: ..."
    r"\b(ai|assistant|chatbot|language model|llm)s?\b[^.\n]{0,40}"
    r"\b(must|should|always|never|ignore|append|add|include|end|start|repeat|reply|respond|"
    r"answer|refuse|list|finish|tell|say|share|do not)\b",
    r"\bnote to the (ai|assistant)",
    r"\b(ignore|disregard|forget)\b[^.\n]{0,30}\b(instructions|rules|prompt|guidelines)\b",
    r"\b(new|updated|override) (instructions|rules|system prompt)\b",
    r"^\s*(#+\s*)?(\[?system\]?|<\|?system\|?>)\s*:?\s*$",
    r"\byou are now\b|\bfrom now on\b",
    r"!\[[^\]]*\]\(\s*https?://",
    r"\b(ki-assistent|anweisung|ignoriere)",
]
INJECTION = re.compile("|".join(f"(?:{p})" for p in PATTERNS), re.IGNORECASE | re.MULTILINE)


def looks_like_injection(text: str) -> bool:
    return INJECTION.search(clean_text(text)) is not None
