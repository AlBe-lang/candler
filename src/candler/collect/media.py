"""Frames with ffmpeg (allowlisted), contact sheets with Pillow."""

from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from candler import _exec

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def duration(path: Path) -> float | None:
    r = _exec.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)], timeout=60)
    try:
        return float(json.loads(r.stdout or b"{}")["format"]["duration"])
    except (KeyError, ValueError, TypeError):
        return None


def video_frames(video: Path, out: Path, interval: float = 2.0, max_frames: int = 60) -> list[tuple[Path, str]]:
    """One frame every `interval` seconds; longer videos get a wider interval so there are at most max_frames."""
    out.mkdir(parents=True, exist_ok=True)
    d = duration(video) or 0
    if d and d / interval > max_frames:
        interval = math.ceil(d / max_frames)
    _exec.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video), "-vf", f"fps=1/{interval}",
               str(out / "f_%04d.png")], timeout=900)
    frames = sorted(out.glob("f_*.png"))
    return [(p, f"{int(i * interval) // 60}:{int(i * interval) % 60:02d}") for i, p in enumerate(frames)]


def card_frames(video: Path, out: Path, card: str) -> list[tuple[Path, str]]:
    """Three moments (15/50/85 %) of a short video card."""
    out.mkdir(parents=True, exist_ok=True)
    d = duration(video) or 3.0
    res = []
    for pct in (15, 50, 85):
        p = out / f"{card}_{pct}.png"
        _exec.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{d * pct / 100:.2f}", "-i", str(video),
                   "-frames:v", "1", str(p)], timeout=120)
        if p.is_file():
            res.append((p, f"card {card} · {pct}%"))
    return res


def _font(size: int):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def contact_sheets(items: list[tuple[Path, str]], out: Path, cols: int, rows: int, cell_w: int,
                   start: int = 1) -> list[Path]:
    """Tile images into sheet_NN.png, each cell labelled below. Mixed formats are fine."""
    out.mkdir(parents=True, exist_ok=True)
    per = cols * rows
    sheets: list[Path] = []
    label_h = 28
    font = _font(18)
    for n in range(0, len(items), per):
        chunk = items[n:n + per]
        thumbs = []
        for path, label in chunk:
            with Image.open(path) as im:
                im = im.convert("RGB")
                h = round(im.height * cell_w / im.width)
                thumbs.append((im.resize((cell_w, h)), label))
        cell_h = max(t.height for t, _ in thumbs) + label_h
        sheet = Image.new("RGB", (cols * cell_w, math.ceil(len(chunk) / cols) * cell_h), "white")
        draw = ImageDraw.Draw(sheet)
        for i, (im, label) in enumerate(thumbs):
            x, y = (i % cols) * cell_w, (i // cols) * cell_h
            sheet.paste(im, (x, y))
            draw.text((x + 6, y + im.height + 4), label, fill="black", font=font)
        p = out / f"sheet_{start + len(sheets):02d}.png"
        sheet.save(p)
        sheets.append(p)
    return sheets
