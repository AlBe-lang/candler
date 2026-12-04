"""Real posts over the network. Skipped by default (pytest -m live).

Post URLs are not stored in this public repository. Pass your own:
    CANDLER_LIVE_URLS="https://... https://..." pytest -m live
"""

import os

import pytest

from candler.collect import collect
from candler.config import Config

URLS = os.environ.get("CANDLER_LIVE_URLS", "").split()


@pytest.mark.live
@pytest.mark.skipif(not URLS, reason="set CANDLER_LIVE_URLS")
@pytest.mark.parametrize("url", URLS)
def test_collect_real_post(url, tmp_path):
    res = collect(url, Config(runs_dir=tmp_path))
    assert res.status == "done", res.notes
    assert (res.run / "meta.json").exists()
