import pytest

from candler.collect.urls import normalize

CASES = [
    ("https://www.instagram.com/reel/Ab3dEfGhIjK/?utm_source=ig_web_copy_link", "ig", "Ab3dEfGhIjK"),
    ("https://www.instagram.com/p/Zy9xWvUtSrQ/?utm_source=ig_web_copy_link&jplx=xx", "ig", "Zy9xWvUtSrQ"),
    ("instagram.com/reels/ABCdef123/", "ig", "ABCdef123"),
    ("https://www.instagram.com/someuser/reel/ABCdef123/", "ig", "ABCdef123"),
    ("https://youtube.com/shorts/aaaaBBBB111?si=XXXXXXXXXXXXXXXX", "yt", "aaaaBBBB111"),
    ("https://youtu.be/cccc-DDD222?si=YYYYYYYYYYYYYYYY", "yt", "cccc-DDD222"),
    ("https://www.youtube.com/watch?v=cccc-DDD222&t=42s&si=z", "yt", "cccc-DDD222"),
    ("https://m.youtube.com/watch?feature=share&v=cccc-DDD222", "yt", "cccc-DDD222"),
    ("https://www.tiktok.com/@someone/video/7312345678901234567?is_from_webapp=1", "tt", "7312345678901234567"),
]


@pytest.mark.parametrize("raw,platform,pid", CASES)
def test_platform_and_id(raw, platform, pid):
    url, p, i = normalize(raw)
    assert (p, i) == (platform, pid)
    assert "utm_" not in url and "si=" not in url and "igsh" not in url


def test_watch_url_keeps_only_v():
    assert normalize("https://www.youtube.com/watch?v=cccc-DDD222&t=42s")[0] == "https://www.youtube.com/watch?v=cccc-DDD222"


def test_unknown_site_gets_stable_id():
    a = normalize("https://example.com/post/1?ref=x")
    b = normalize("https://example.com/post/1")
    assert a[1] == "web" and a[2] == b[2] and len(a[2]) == 10
