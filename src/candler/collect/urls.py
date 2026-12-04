"""Normalize a post URL and work out (platform, id)."""

from __future__ import annotations

import hashlib
import re
from urllib.parse import parse_qs, urlsplit, urlunsplit

PATTERNS = [
    ("ig", re.compile(r"(?:^|\.)instagram\.com$"), re.compile(r"^/(?:[^/]+/)?(?:reel|reels|p|tv)/([A-Za-z0-9_-]+)")),
    ("yt", re.compile(r"(?:^|\.)youtube\.com$"), re.compile(r"^/(?:shorts|live|embed)/([A-Za-z0-9_-]{6,})")),
    ("yt", re.compile(r"^youtu\.be$"), re.compile(r"^/([A-Za-z0-9_-]{6,})")),
    ("tt", re.compile(r"(?:^|\.)tiktok\.com$"), re.compile(r"/video/(\d+)")),
]


def normalize(raw: str) -> tuple[str, str, str]:
    """Return (clean_url, platform, post_id). Tracking parameters are dropped."""
    raw = raw.strip()
    if "://" not in raw:
        raw = "https://" + raw
    parts = urlsplit(raw)
    host = (parts.hostname or "").lower()
    if host.startswith("m."):
        host = host[2:]
    path = parts.path or "/"

    if re.search(r"(?:^|\.)youtube\.com$", host) and path.rstrip("/") == "/watch":
        vid = (parse_qs(parts.query).get("v") or [""])[0]
        if re.fullmatch(r"[A-Za-z0-9_-]{6,}", vid):
            return f"https://www.youtube.com/watch?v={vid}", "yt", vid

    for platform, host_re, path_re in PATTERNS:
        if host_re.search(host):
            m = path_re.search(path)
            if m:
                clean = urlunsplit(("https", host if platform != "yt" or host == "youtu.be" else "www.youtube.com", path, "", ""))
                return clean, platform, m.group(1)

    clean = urlunsplit((parts.scheme or "https", parts.netloc, path, "", ""))
    return clean, "web", hashlib.sha1(clean.encode()).hexdigest()[:10]
