"""Ad and sponsorship signals → ads.json.

Sources: SponsorBlock (YouTube only), and words or links in the caption, the creator's
own comments, and subtitles. These lower trust in the *source*; they say nothing about
whether the code is safe. The model reads ads.json and reflects it in the source score.

SponsorBlock is asked with a 4-character hash prefix of the video ID, so the server
does not learn which video is being inspected.
"""

from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

SPONSORBLOCK = "https://sponsor.ajay.app/api/skipSegments/"
SB_CATEGORIES = ["sponsor", "selfpromo", "exclusive_access"]

DISCLOSURE = re.compile(
    r"(유료\s*광고|광고\s*포함|#광고|\[광고\]|협찬|제작\s*지원|지원을\s*받아|원고료|소정의|"
    r"paid partnership|paid promotion|sponsored|#ad\b|#sponsor|\bad:|in partnership with)", re.I)
PROMO = re.compile(
    r"(전자책|강의|클래스|강좌|쿠폰|할인|구매\s*(?:링크|하기|처|문의)|결제\s*(?:링크|하기|페이지)|프로모션|파트너스|"
    r"e-?book|course|discount|coupon|promo code|use code|affiliate|% off|buy now)", re.I)
AFFILIATE = re.compile(
    r"((?:https?://)?(?:link\.coupang\.com|coupa\.ng|amzn\.to|s\.click\.aliexpress\.com|a\.aliexpress\.com)/\S*"
    r"|(?:https?://)?(?:www\.)?amazon\.[a-z.]+/\S*[?&]tag=\S*)", re.I)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def sponsorblock(video_id: str) -> dict:
    """Segments the SponsorBlock community marked as sponsor / self-promotion / whole-video sponsored."""
    prefix = hashlib.sha256(video_id.encode()).hexdigest()[:4]
    url = SPONSORBLOCK + prefix + "?" + urllib.parse.urlencode({"categories": json.dumps(SB_CATEGORIES)})
    req = urllib.request.Request(url, headers={"User-Agent": "candler"})
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=15) as r:
            data = json.loads(r.read(2_000_000))
    except urllib.error.HTTPError as e:
        if e.code == 404:  # no segments for any video with this prefix
            return {"status": "none", "segments": []}
        return {"status": "error", "error": f"HTTP {e.code}", "segments": []}
    except (OSError, ValueError) as e:
        return {"status": "error", "error": type(e).__name__, "segments": []}
    segs = []
    for v in data if isinstance(data, list) else []:
        if v.get("videoID") != video_id:
            continue
        for s in v.get("segments") or []:
            start, end = (s.get("segment") or [0, 0])[:2]
            segs.append({"category": s.get("category"), "start": round(float(start), 1), "end": round(float(end), 1),
                         "whole_video": s.get("actionType") == "full"})
    return {"status": "found" if segs else "none", "segments": segs}


def _lines(source: str, text: str, rx: re.Pattern) -> list[dict]:
    return [{"source": source, "line": i, "text": line.strip()[:160]}
            for i, line in enumerate(text.splitlines(), 1) if rx.search(line)]


def collect(info: dict, run: Path, platform: str, online: bool = True) -> dict:
    texts = {"description": info.get("description") or ""}
    own = [c.get("text") or "" for c in info.get("comments") or [] if c.get("author_is_uploader")]
    if own:
        texts["creator comments"] = "\n".join(own)
    for p in sorted(run.glob("src*.txt")):
        texts[p.name] = p.read_text(encoding="utf-8", errors="replace")

    out: dict = {"sponsorblock": {"status": "not_youtube", "segments": []},
                 "disclosure": [], "promo": [], "affiliate_links": []}
    if platform == "yt" and info.get("id"):
        out["sponsorblock"] = sponsorblock(info["id"]) if online else {"status": "skipped", "segments": []}
    for src, text in texts.items():
        out["disclosure"] += _lines(src, text, DISCLOSURE)
        out["promo"] += _lines(src, text, PROMO)
        out["affiliate_links"] += [m.group(0) for m in AFFILIATE.finditer(text)]
    out["affiliate_links"] = sorted(set(out["affiliate_links"]))
    out["summary"] = [k for k, hit in (
        ("sponsorblock", out["sponsorblock"]["status"] == "found"), ("disclosure", out["disclosure"]),
        ("promo", out["promo"]), ("affiliate_links", out["affiliate_links"])) if hit]
    return out
