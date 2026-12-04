"""Links, repositories, and "the real thing is somewhere else" signals in captions and comments."""

from __future__ import annotations

import re

LINK = re.compile(r"(?:https?://)?(?:www\.)?[A-Za-z0-9.-]+\.(?:com|io|ai|dev|app|sh|so|kr|me|ly|co|gl|xyz|org|net|page|site)(?:/[^\s)\"'<>]*)?")
REPO = re.compile(r"github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)")

FLAGS = {
    "dm_gate": re.compile(r"(댓글.{0,15}(DM|디엠)|DM으로|디엠으로|comment\b.{0,30}\b(DM|link|send)|\bDM me\b)", re.I),
    "link_in_bio": re.compile(r"(링크트리|linktr\.ee|프로필 링크|link in (my )?bio|bio link)", re.I),
    "shortener": re.compile(r"\b(bit\.ly|han\.gl|me2\.kr|t\.co|lnkd\.in|tinyurl\.com|goo\.gl|buly\.kr)/", re.I),
    "promo": re.compile(r"(전자책|강의|할인|쿠폰|유료\s*광고|협찬|지원을 받아|sponsored|#ad\b|affiliate|promo code|discount|e-?book|course)", re.I),
}


def links(text: str) -> list[str]:
    return sorted({m.group(0).rstrip(".,") for m in LINK.finditer(text)})


def repos(text: str) -> list[str]:
    return sorted({m.group(1).removesuffix(".git").rstrip(".,") for m in REPO.finditer(text)})


def flags(text: str) -> list[dict]:
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        for kind, rx in FLAGS.items():
            if rx.search(line):
                out.append({"kind": kind, "line": i, "text": line.strip()[:160]})
    return out
