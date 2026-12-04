"""collect() with yt-dlp replaced by fakes: no network."""

import json

from PIL import Image

from candler import collect as collect_pkg
from candler.collect import ytdlp
from candler.config import Config, Cookies


def _fake_info(info):
    def fetch_info(url, run, name, cookies=None):
        (run / "src.info.json").write_text(json.dumps(info), encoding="utf-8")
        return info
    return fetch_info


def test_info_survives_subtitle_429(tmp_path, monkeypatch):
    """A 429 on one subtitle track must not lose the info file."""
    info = {"_type": "video", "title": "t", "description": "see github.com/a/b", "comments": [], "comment_count": 0}
    monkeypatch.setattr(ytdlp, "fetch_info", _fake_info(info))
    monkeypatch.setattr(ytdlp, "fetch_subs", lambda *a, **k: [])   # 429 handling itself: next test
    monkeypatch.setattr(ytdlp, "fetch_media", lambda *a, **k: None)
    res = collect_pkg.collect("https://youtu.be/abcdefghijk", Config(runs_dir=tmp_path))
    assert res.status == "done" and (res.run / "meta.json").exists()
    assert json.loads((res.run / "signals.json").read_text())["repos"] == ["a/b"]
    assert (tmp_path / ".active").exists()


def test_real_fetch_subs_swallows_errors(tmp_path, monkeypatch):
    class Boom:
        def __init__(self, *a, **k): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def download(self, urls): raise RuntimeError("HTTP Error 429")
    monkeypatch.setattr(ytdlp.yt_dlp, "YoutubeDL", Boom)
    (tmp_path / "logs").mkdir()
    assert ytdlp.fetch_subs("https://youtu.be/x", tmp_path) == []


def test_fetch_info_ignores_failed_carousel_items(tmp_path, monkeypatch):
    """One image card ("No video formats found") must not abort the whole post."""
    seen = {}

    class Capture:
        def __init__(self, opts): seen.update(opts)
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def extract_info(self, url, download): return {"_type": "playlist", "entries": [None, {"id": "b"}]}
        def sanitize_info(self, info): return info
    monkeypatch.setattr(ytdlp.yt_dlp, "YoutubeDL", Capture)
    (tmp_path / "logs").mkdir()
    assert ytdlp.fetch_info("https://www.instagram.com/p/X/", tmp_path, "t")["_type"] == "playlist"
    assert seen["ignoreerrors"] is True and "cookiesfrombrowser" not in seen


def test_carousel_mixes_video_and_image_cards(tmp_path, monkeypatch):
    info = {"_type": "playlist", "playlist_count": 3, "description": "", "comments": [], "comment_count": 5}
    monkeypatch.setattr(ytdlp, "fetch_info", _fake_info(info))

    def media_fake(url, run, carousel, cookies=None):
        Image.new("RGB", (200, 250), "red").save(run / "media" / "02.jpg")
        Image.new("RGB", (200, 250), "blue").save(run / "media" / "03_thumb.jpg")
    monkeypatch.setattr(ytdlp, "fetch_media", media_fake)
    res = collect_pkg.collect("https://www.instagram.com/p/XYZ123/", Config(runs_dir=tmp_path))
    assert res.kind == "carousel" and res.missing == ["card 01"] and res.sheets == 1


def test_cookies_only_when_configured(tmp_path, monkeypatch):
    seen = []

    def fetch_info(url, run, name, cookies=None):
        seen.append(cookies)
        return None
    monkeypatch.setattr(ytdlp, "fetch_info", fetch_info)
    collect_pkg.collect("https://www.instagram.com/reel/A1/", Config(runs_dir=tmp_path))
    assert seen == [None]
    seen.clear()
    cfg = Config(runs_dir=tmp_path, cookies=Cookies(enabled=True, browser="chrome", profile="Profile 2"))
    collect_pkg.collect("https://www.instagram.com/reel/A1/", cfg)
    assert seen == [None, ("chrome", "Profile 2", None, None)]


def test_vtt_to_text_dedupes(tmp_path):
    v = tmp_path / "src.ko.vtt"
    v.write_text("WEBVTT\n\n00:00.000 --> 00:01.000\n안녕 <c>하세요</c>\n\n00:01.000 --> 00:02.000\n안녕 하세요\n\n"
                 "00:02.000 --> 00:03.000\n다음 줄 &amp; 끝\n", encoding="utf-8")
    assert ytdlp.vtt_to_text(v).read_text(encoding="utf-8") == "안녕 하세요\n다음 줄 & 끝\n"
