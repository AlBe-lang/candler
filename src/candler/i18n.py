"""Two-language messages. Keys live in locales/en.toml and locales/ko.toml."""

from __future__ import annotations

import tomllib
from functools import lru_cache
from importlib import resources


@lru_cache(maxsize=None)
def table(lang: str) -> dict[str, str]:
    data = resources.files("candler.locales").joinpath(f"{lang}.toml").read_bytes()
    return tomllib.loads(data.decode("utf-8"))


def t(key: str, lang: str = "en", **kw) -> str:
    msgs = table(lang if lang in ("ko", "en") else "en")
    text = msgs.get(key) or table("en").get(key) or key
    return text.format(**kw) if kw else text
