import hashlib
import io
import json
import urllib.error

from PIL import Image

from candler import collect as collect_pkg
from candler.collect import ads, ytdlp
from candler.config import Config


def _info(**kw):
    return {"_type": "video", "id": "abcdefghijk", "description": "", "comments": [], "comment_count": 0, **kw}


def test_words_and_links(tmp_path):
    (tmp_path / "src.ko.txt").write_text("이 영상은 유료 광고를 포함하고 있습니다\n본문\n", encoding="utf-8")
    info = _info(description="전자책 50% 할인 쿠폰\nhttps://link.coupang.com/a/xyz\nsee github.com/a/b",
                 comments=[{"author_is_uploader": True, "text": "use code SAVE10"},
                           {"author_is_uploader": False, "text": "sponsored? 할인?"}])
    out = ads.collect(info, tmp_path, "ig")
    assert out["sponsorblock"]["status"] == "not_youtube"
    assert [d["source"] for d in out["disclosure"]] == ["src.ko.txt"]
    assert {p["source"] for p in out["promo"]} == {"description", "creator comments"}  # viewers' comments ignored
    assert out["affiliate_links"] == ["https://link.coupang.com/a/xyz"]
    assert out["summary"] == ["disclosure", "promo", "affiliate_links"]


def test_purchase_words_need_selling_context(tmp_path):
    """A UI tip that mentions a checkout button is not a sales pitch."""
    tip = "스와이프 버튼: 결제나 주문 확정처럼 한 번 더 확인이 필요한 화면에 어울려요\n구매 버튼은 눈에 띄게"
    assert ads.collect(_info(description=tip), tmp_path, "ig")["promo"] == []
    pitch = ads.collect(_info(description="구매 링크는 프로필에\n결제하기 누르면 바로 시작"), tmp_path, "ig")["promo"]
    assert [p["line"] for p in pitch] == [1, 2]


def test_clean_post_has_empty_summary(tmp_path):
    assert ads.collect(_info(description="how I set up my editor"), tmp_path, "yt", online=False)["summary"] == []


def test_sponsorblock_sends_only_hash_prefix(monkeypatch):
    seen = []
    body = [{"videoID": "other", "segments": [{"category": "sponsor", "segment": [1, 2]}]},
            {"videoID": "abcdefghijk", "segments": [{"category": "sponsor", "segment": [10.04, 42.5], "actionType": "skip"},
                                                    {"category": "exclusive_access", "segment": [0, 0], "actionType": "full"}]}]

    class Opener:
        def open(self, req, timeout):
            seen.append(req.full_url)
            return io.BytesIO(json.dumps(body).encode())
    monkeypatch.setattr(ads.urllib.request, "build_opener", lambda *a: Opener())
    out = ads.sponsorblock("abcdefghijk")
    prefix = hashlib.sha256(b"abcdefghijk").hexdigest()[:4]
    assert seen[0].startswith(f"https://sponsor.ajay.app/api/skipSegments/{prefix}?") and "abcdefghijk" not in seen[0]
    assert out["status"] == "found" and len(out["segments"]) == 2
    assert out["segments"][0] == {"category": "sponsor", "start": 10.0, "end": 42.5, "whole_video": False}
    assert out["segments"][1]["whole_video"] is True


def test_sponsorblock_404_and_errors(monkeypatch):
    class Opener:
        def __init__(self, exc): self.exc = exc
        def open(self, req, timeout): raise self.exc
    monkeypatch.setattr(ads.urllib.request, "build_opener",
                        lambda *a: Opener(urllib.error.HTTPError("u", 404, "nf", {}, None)))
    assert ads.sponsorblock("x")["status"] == "none"
    monkeypatch.setattr(ads.urllib.request, "build_opener", lambda *a: Opener(TimeoutError()))
    assert ads.sponsorblock("x") == {"status": "error", "error": "TimeoutError", "segments": []}


def _fake_info(info):
    def fetch_info(url, run, name, cookies=None):
        (run / "src.info.json").write_text(json.dumps(info), encoding="utf-8")
        return info
    return fetch_info


def test_carousel_image_card_is_the_original(tmp_path, monkeypatch):
    """Image cards have no video formats; their thumbnail is the original image."""
    info = {"_type": "playlist", "playlist_count": 2, "description": "#광고 협찬", "comments": [], "comment_count": 0,
            "entries": [{"formats": [{"url": "v"}]}, {"formats": []}]}
    monkeypatch.setattr(ytdlp, "fetch_info", _fake_info(info))

    def media_fake(url, run, carousel, cookies=None):
        Image.new("RGB", (200, 250), "red").save(run / "media" / "01_thumb.jpg")
        Image.new("RGB", (200, 250), "blue").save(run / "media" / "02_thumb.jpg")
    monkeypatch.setattr(ytdlp, "fetch_media", media_fake)
    monkeypatch.setattr(collect_pkg.shutil, "which", lambda n: None)
    res = collect_pkg.collect("https://www.instagram.com/p/XYZ123/", Config(runs_dir=tmp_path))
    thumb_notes = [n for n in res.notes if "thumbnail" in n]
    assert res.missing == [] and len(thumb_notes) == 1 and "01" in thumb_notes[0]  # only the video card is flagged
    assert json.loads((res.run / "ads.json").read_text())["summary"] == ["disclosure"]


def test_single_image_post(tmp_path, monkeypatch):
    monkeypatch.setattr(ytdlp, "fetch_info", _fake_info(_info(formats=[])))
    monkeypatch.setattr(ytdlp, "fetch_subs", lambda *a, **k: [])
    monkeypatch.setattr(ytdlp, "fetch_media",
                        lambda url, run, carousel, cookies=None: Image.new("RGB", (300, 300)).save(run / "media" / "post_thumb.jpg"))
    res = collect_pkg.collect("https://www.instagram.com/p/IMG1/", Config(runs_dir=tmp_path))
    assert res.kind == "image" and res.sheets == 1 and res.missing == []
