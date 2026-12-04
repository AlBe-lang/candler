import shutil

import pytest
from PIL import Image

from candler import _exec
from candler.collect import media

needs_ffmpeg = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg missing")


def _video(path, seconds=6):
    _exec.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"testsrc=duration={seconds}:size=320x240:rate=10",
               "-pix_fmt", "yuv420p", str(path)], timeout=120)
    return path


@needs_ffmpeg
def test_video_frames_and_sheet(tmp_path):
    v = _video(tmp_path / "v.mp4", 6)
    frames = media.video_frames(v, tmp_path / "f", interval=2)
    assert len(frames) == 3 and frames[1][1] == "0:02"
    sheets = media.contact_sheets(frames, tmp_path / "s", cols=5, rows=2, cell_w=200)
    assert [s.name for s in sheets] == ["sheet_01.png"]


@needs_ffmpeg
def test_long_video_interval_widens(tmp_path):
    v = _video(tmp_path / "v.mp4", 30)
    assert len(media.video_frames(v, tmp_path / "f", interval=1, max_frames=10)) <= 11


@needs_ffmpeg
def test_card_frames_three_moments(tmp_path):
    v = _video(tmp_path / "03.mp4", 3)
    out = media.card_frames(v, tmp_path / "c", "03")
    assert [label for _, label in out] == ["card 03 · 15%", "card 03 · 50%", "card 03 · 85%"]


def test_mixed_formats_make_one_sheet(tmp_path):
    items = []
    for i, ext in enumerate(["png", "jpg", "webp", "png"]):
        p = tmp_path / f"{i}.{ext}"
        Image.new("RGB", (300 + i * 10, 400), (i * 40, 100, 200)).save(p)
        items.append((p, f"card {i:02d}"))
    sheets = media.contact_sheets(items, tmp_path / "s", cols=3, rows=2, cell_w=150)
    assert len(sheets) == 1
    with Image.open(sheets[0]) as im:
        assert im.width == 450
