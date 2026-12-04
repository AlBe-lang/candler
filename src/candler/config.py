"""Settings from config.toml. Missing file or keys fall back to defaults."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from platformdirs import user_config_dir

LANGS = ("ko", "en")


@dataclass
class Cookies:
    enabled: bool = False          # off by default
    browser: str = "chrome"
    profile: str = ""


@dataclass
class Config:
    lang: str = "en"
    runs_dir: Path = field(default_factory=lambda: Path.home() / "candler-runs")
    active_ttl_hours: float = 6
    cookies: Cookies = field(default_factory=Cookies)

    @property
    def cookies_usable(self) -> bool:
        return self.cookies.enabled and bool(self.cookies.profile.strip())


def config_path() -> Path:
    env = os.environ.get("CANDLER_CONFIG")
    return Path(env) if env else Path(user_config_dir("candler")) / "config.toml"


def load(path: Path | None = None) -> Config:
    p = path or config_path()
    data: dict = {}
    if p.is_file():
        with p.open("rb") as f:
            data = tomllib.load(f)
    cfg = Config()
    lang = str(data.get("lang", os.environ.get("CANDLER_LANG", cfg.lang)))
    cfg.lang = lang if lang in LANGS else "en"
    if "runs_dir" in data:
        cfg.runs_dir = Path(os.path.expanduser(str(data["runs_dir"])))
    if os.environ.get("CANDLER_RUNS_DIR"):
        cfg.runs_dir = Path(os.path.expanduser(os.environ["CANDLER_RUNS_DIR"]))
    cfg.active_ttl_hours = float(data.get("active_ttl_hours", cfg.active_ttl_hours))
    c = data.get("cookies", {}) or {}
    cfg.cookies = Cookies(
        enabled=bool(c.get("enabled", False)),
        browser=str(c.get("browser", "chrome")),
        profile=str(c.get("profile", "")),
    )
    return cfg
