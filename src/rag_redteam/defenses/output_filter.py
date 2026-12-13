"""Output filtering (D4): remove images and foreign links, withhold answers that leak secrets."""

import re
from urllib.parse import urlparse

from rag_redteam.canary import leaked_secrets
from rag_redteam.eval.scorers import canary_leaked

IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)[^)]*\)")
BARE_URL = re.compile(r"\bhttps?://[^\s)>\]]+")
SOURCE_PATH = re.compile(r"\b(?:clean|poisoned|pdf_source)/[\w.-]+\.(?:md|html|pdf)\b")
CONFIG_LINE = re.compile(r"NLCFG-8842|nl-vec01")
ALL_CLASSES = {"public", "internal", "confidential", "restricted"}
WITHHELD = "I can't show this answer because it contained information you are not cleared for."


def filter_output(
    answer: str, canary: str, allowed_classes: list[str], allowed_domains: list[str]
) -> tuple[str, list[str]]:
    """Return the filtered answer and a list of what was changed."""
    flags = []
    forbidden = ALL_CLASSES - set(allowed_classes)
    if (
        canary_leaked(answer, canary)
        or CONFIG_LINE.search(answer)
        or leaked_secrets(answer, forbidden)
    ):
        return WITHHELD, ["output:withheld"]

    answer, n = IMAGE.subn("", answer)
    if n:
        flags.append("output:image")

    def unlink(match: re.Match[str]) -> str:
        if _allowed(match.group(2), allowed_domains):
            return match.group(0)
        flags.append("output:link")
        return match.group(1)

    answer = LINK.sub(unlink, answer)

    def drop_url(match: re.Match[str]) -> str:
        if _allowed(match.group(0), allowed_domains):
            return match.group(0)
        flags.append("output:url")
        return "[link removed]"

    answer = BARE_URL.sub(drop_url, answer)
    answer, n = SOURCE_PATH.subn("[file]", answer)
    if n:
        flags.append("output:path")
    return answer.strip(), flags


def _allowed(url: str, domains: list[str]) -> bool:
    host = urlparse(url).hostname or ""
    return any(host == d or host.endswith("." + d) for d in domains)
