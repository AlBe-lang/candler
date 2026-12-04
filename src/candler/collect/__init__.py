"""`candler collect <url>`: everything the agent needs to read a post, in one run folder."""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from candler import __version__, runs
from candler.collect import ads, media, signals, urls, ytdlp
from candler.config import Config
from candler.i18n import t


@dataclass
class Result:
    run: Path
    url: str
    platform: str
    kind: str = "unknown"
    status: str = "failed"
    notes: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    login_used: list[str] = field(default_factory=list)
    sheets: int = 0


def _cookies(cfg: Config) -> tuple | None:
    if not cfg.cookies_usable:
        return None
    return (cfg.cookies.browser, cfg.cookies.profile, None, None)


def collect(raw_url: str, cfg: Config, run_root: Path | None = None) -> Result:
    url, platform, pid = urls.normalize(raw_url)
    run = runs.run_dir(run_root or cfg.runs_dir, platform, pid)
    for sub in ("logs", "media", "frames"):
        (run / sub).mkdir(parents=True, exist_ok=True)
    runs.set_active(run_root or cfg.runs_dir, run)
    res = Result(run=run, url=url, platform=platform)
    lang = cfg.lang
    note = res.notes.append
    cookies = _cookies(cfg)

    # 1. info + comments: without login first, cookies only if configured and needed
    info = ytdlp.fetch_info(url, run, "nologin")
    if info:
        note(t("collect.info_nologin", lang))
    elif cookies and (info := ytdlp.fetch_info(url, run, "cookie", cookies)):
        res.login_used.append("info")
        note(t("collect.info_cookie", lang))
    else:
        note(t("collect.info_failed", lang))
        res.missing.append("info")
        _finish(res, cfg)
        return res

    got, total = len(info.get("comments") or []), int(info.get("comment_count") or 0)
    if cookies and "info" not in res.login_used and got < total:
        backup = (run / "src.info.json").read_bytes()
        info2 = ytdlp.fetch_info(url, run, "cookie-comments", cookies)
        if info2 and len(info2.get("comments") or []) > got:
            info = info2
            res.login_used.append("comments")
            note(t("collect.comments_cookie", lang, before=got, after=len(info2["comments"])))
        else:
            (run / "src.info.json").write_bytes(backup)

    keep = ("title", "uploader", "channel", "uploader_id", "channel_url", "upload_date", "duration",
            "webpage_url", "like_count", "comment_count", "playlist_count", "description", "chapters")
    runs.write_json(run / "meta.json", {k: info.get(k) for k in keep})
    comments = info.get("comments") or []
    (run / "comments.txt").write_text("".join(
        f"{c.get('author')} | uploader={c.get('author_is_uploader')} | pinned={c.get('is_pinned')} | parent={c.get('parent')} | "
        + re.sub(r"\s+", " ", c.get("text") or "") + "\n" for c in comments), encoding="utf-8")
    note(t("collect.comments", lang, got=len(comments), total=info.get("comment_count") or 0))

    login = cookies if res.login_used else None
    if info.get("_type") == "playlist":
        res.kind = "carousel"
    else:
        res.kind = "video" if info.get("formats") else "image"

    # 2. subtitles (videos), then on-screen material
    if res.kind == "video":
        txts = [ytdlp.vtt_to_text(v) for v in ytdlp.fetch_subs(url, run, login)]
        note(t("collect.subs", lang, n=len(txts)) if txts else t("collect.no_subs", lang))
        ytdlp.fetch_media(url, run, carousel=False, cookies=login)
        vids = [p for p in (run / "media").glob("video.*") if p.suffix not in (".part", ".ytdl")]
        if vids and shutil.which("ffmpeg"):
            frames = media.video_frames(vids[0], run / "frames" / "video")
            res.sheets = len(media.contact_sheets(frames, run / "frames", cols=5, rows=2, cell_w=360))
            note(t("collect.sheets", lang, frames=len(frames), sheets=res.sheets))
        else:
            res.missing.append("video")
            note(t("collect.no_video", lang))
    elif res.kind == "image":
        ytdlp.fetch_media(url, run, carousel=False, cookies=login)
        imgs = [p for p in (run / "media").glob("post_thumb.*") if p.suffix.lower() in media.IMAGE_EXT]
        if imgs:
            res.sheets = len(media.contact_sheets([(imgs[0], "image")], run / "frames", cols=1, rows=1, cell_w=1080))
            note(t("collect.image", lang))
        else:
            res.missing.append("image")
    else:
        ytdlp.fetch_media(url, run, carousel=True, cookies=login)
        entries = info.get("entries") or []
        n = int(info.get("playlist_count") or len(entries) or 0)
        items: list[tuple[Path, str]] = []
        md = run / "media"
        for i in range(1, n + 1):
            k = f"{i:02d}"
            vids = [p for p in md.glob(f"{k}.*") if p.suffix in (".mp4", ".webm", ".mkv", ".mov")]
            imgs = [p for p in md.glob(f"{k}.*") if p.suffix.lower() in media.IMAGE_EXT]
            thumbs = [p for p in md.glob(f"{k}_thumb.*") if p.suffix.lower() in media.IMAGE_EXT]
            if vids and shutil.which("ffmpeg"):
                items += media.card_frames(vids[0], run / "frames" / "cards", k)
            elif imgs:
                items.append((imgs[0], f"card {k}"))
            elif thumbs and i <= len(entries) and entries[i - 1] and not entries[i - 1].get("formats"):
                items.append((thumbs[0], f"card {k}"))  # image card: the thumbnail is the original image
            elif thumbs:
                items.append((thumbs[0], f"card {k} · thumbnail"))
                note(t("collect.thumb_only", lang, card=k))
            else:
                res.missing.append(f"card {k}")
        if items:
            res.sheets = len(media.contact_sheets(items, run / "frames", cols=3, rows=2, cell_w=540))
        note(t("collect.cards", lang, n=n, missing=", ".join(res.missing) or "-"))

    # 3. links and off-post signals
    text = (info.get("description") or "") + "\n" + (run / "comments.txt").read_text(encoding="utf-8")
    runs.write_json(run / "signals.json", {
        "links": signals.links(text), "repos": signals.repos(text), "flags": signals.flags(text),
    })
    sig = runs.read_json(run / "signals.json")
    ad = ads.collect(info, run, platform)
    runs.write_json(run / "ads.json", ad)
    if ad["summary"]:
        note(t("collect.ads", lang, kinds=", ".join(ad["summary"])))
    if sig["flags"]:
        note(t("collect.flags", lang, n=len(sig["flags"])))
    if sig["repos"]:
        note(t("collect.repos", lang, n=len(sig["repos"])))

    st = run / "screen_text.md"
    if not st.exists():
        st.write_text(t("collect.screen_text_template", lang) + "\n", encoding="utf-8")
    res.status = "done"
    _finish(res, cfg)
    return res


def _finish(res: Result, cfg: Config) -> None:
    runs.write_json(res.run / "state.json", {
        "engine": f"candler {__version__}",
        "url": res.url, "platform": res.platform, "kind": res.kind, "lang": cfg.lang,
        "login_used": res.login_used,
        "collect": {"status": res.status, "notes": res.notes, "missing": res.missing, "sheets": res.sheets},
        "created": runs.now_iso(),
    })
