"""yt-dlp as a library (Unlicense). Info and comments first, subtitles separately.

Asking for every subtitle language pulls in
auto-translated tracks, YouTube answers 429, and yt-dlp writes the info file
after the subtitles, so one failed subtitle would lose everything.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import yt_dlp

SUB_LANGS = ["ko-orig", "ko", "en-orig", "en", "-live_chat"]
VIDEO_FORMAT = "bv*[height<=720]+ba/b[height<=720]/b"


class _Log:
    def __init__(self, path: Path):
        self.f = path.open("a", encoding="utf-8")

    def debug(self, msg):
        if not msg.startswith("[debug]"):
            self.f.write(msg + "\n")

    def info(self, msg):
        self.f.write(msg + "\n")

    def warning(self, msg):
        self.f.write("WARNING " + msg + "\n")

    def error(self, msg):
        self.f.write("ERROR " + msg + "\n")

    def close(self):
        self.f.close()


def _opts(log: _Log, cookies: tuple | None, **extra) -> dict:
    o = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "logger": log,
        "socket_timeout": 30,
        "extractor_args": {"youtube": {"max_comments": ["200"]}},
        # an image post or image card has no video formats; keep the item (its thumbnail
        # is the original image) instead of dropping it.
        "ignore_no_formats_error": True,
    }
    if cookies:
        o["cookiesfrombrowser"] = cookies
    o.update(extra)
    return o


def fetch_info(url: str, run: Path, name: str, cookies: tuple | None = None) -> dict | None:
    """Metadata + comments, no download. Writes src.info.json. None on failure.

    ignoreerrors: in a carousel, an image item raises "No video formats found";
    that must not throw away the rest of the post.
    """
    log = _Log(run / "logs" / f"info-{name}.log")
    try:
        with yt_dlp.YoutubeDL(_opts(log, cookies, skip_download=True, getcomments=True, ignoreerrors=True)) as y:
            info = y.sanitize_info(y.extract_info(url, download=False))
    except Exception as e:  # yt-dlp raises many types; any failure means "no info"
        log.error(f"{type(e).__name__}: {e}")
        return None
    finally:
        log.close()
    if not info:
        return None
    (run / "src.info.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    return info


def fetch_subs(url: str, run: Path, cookies: tuple | None = None) -> list[Path]:
    """Original, Korean, and English subtitles only. A failed track does not stop the others."""
    log = _Log(run / "logs" / "subs.log")
    try:
        with yt_dlp.YoutubeDL(_opts(
            log, cookies, skip_download=True, writesubtitles=True, writeautomaticsub=True,
            subtitleslangs=SUB_LANGS, subtitlesformat="vtt", ignoreerrors=True,
            sleep_interval_subtitles=1, outtmpl=str(run / "src"),
        )) as y:
            y.download([url])
    except Exception as e:
        log.error(f"{type(e).__name__}: {e}")
    finally:
        log.close()
    return sorted(run.glob("src*.vtt"))


def fetch_media(url: str, run: Path, carousel: bool, cookies: tuple | None = None) -> None:
    """Video (or every carousel item) at 720p or less, plus thumbnails (the original image for image items)."""
    media = run / "media"
    media.mkdir(exist_ok=True)
    log = _Log(run / "logs" / "media.log")
    tmpl = str(media / ("%(playlist_index)02d.%(ext)s" if carousel else "video.%(ext)s"))
    try:
        with yt_dlp.YoutubeDL(_opts(log, cookies, format=VIDEO_FORMAT, ignoreerrors=True,
                                    outtmpl={"default": tmpl}, merge_output_format="mp4")) as y:
            y.download([url])
        thumb = "%(playlist_index)02d_thumb.%(ext)s" if carousel else "post_thumb.%(ext)s"
        with yt_dlp.YoutubeDL(_opts(log, cookies, skip_download=True, writethumbnail=True, ignoreerrors=True,
                                    outtmpl={"thumbnail": str(media / thumb)})) as y:
            y.download([url])
    except Exception as e:
        log.error(f"{type(e).__name__}: {e}")
    finally:
        log.close()


_TAG = re.compile(r"<[^>]+>")


def vtt_to_text(vtt: Path) -> Path:
    """Strip timing and tags, drop the repeated lines auto-captions produce."""
    seen: set[str] = set()
    out: list[str] = []
    for line in vtt.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s or s.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")) or "-->" in s or s.isdigit():
            continue
        s = _TAG.sub("", s).replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&").strip()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    txt = vtt.with_suffix(".txt")
    txt.write_text("\n".join(out) + ("\n" if out else ""), encoding="utf-8")
    return txt
