import base64
import hashlib
import io
import json
import stat
import tarfile
import zipfile

import pytest

from candler import fetch
from candler.fetch import IntegrityError, UnsafeArchive, parse_package, safe_extract_zip


def _tgz(files):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for name, data in files.items():
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            tf.addfile(ti, io.BytesIO(data))
    return buf.getvalue()


def _zip(files, links=()):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in files.items():
            zf.writestr(name, data)
        for name in links:
            zi = zipfile.ZipInfo(name)
            zi.external_attr = (stat.S_IFLNK | 0o777) << 16
            zf.writestr(zi, "/etc/passwd")
    return buf.getvalue()


def _fake(monkeypatch, routes):
    seen = []

    def get(url, max_bytes=fetch.MAX_BYTES):
        seen.append(url)
        return routes[url]
    monkeypatch.setattr(fetch, "_get", get)
    return seen


@pytest.mark.parametrize("src,want", [
    ("npm:skills", ("npm", "skills", None)),
    ("npm:skills@1.2.3", ("npm", "skills", "1.2.3")),
    ("npm:@scope/pkg@0.1.0-beta.1", ("npm", "@scope/pkg", "0.1.0-beta.1")),
    ("npm:@scope/pkg", ("npm", "@scope/pkg", None)),
    ("pypi:yt-dlp", ("pypi", "yt-dlp", None)),
    ("pypi:yt_dlp==2025.1.1", ("pypi", "yt_dlp", "2025.1.1")),
])
def test_parse_package(src, want):
    assert parse_package(src) == want


@pytest.mark.parametrize("src", ["npm:../x", "npm:a b", "npm:x@1;rm", "pypi:-x", "pypi:x==1 2", "gem:x", "npm:x@../1"])
def test_parse_package_rejects(src):
    with pytest.raises(ValueError):
        parse_package(src)


def _npm_routes(tar, integrity=None, scripts=None):
    meta = {"dist-tags": {"latest": "1.0.0"}, "versions": {"1.0.0": {
        "dist": {"tarball": "https://registry.npmjs.org/demo/-/demo-1.0.0.tgz",
                 "integrity": integrity or "sha512-" + base64.b64encode(hashlib.sha512(tar).digest()).decode()},
        "scripts": scripts or {}, "bin": {"demo": "cli.js"}}}}
    return {"https://registry.npmjs.org/demo": json.dumps(meta).encode(),
            "https://registry.npmjs.org/demo/-/demo-1.0.0.tgz": tar}


def test_npm_fetch_records_autorun_scripts(monkeypatch, tmp_path):
    tar = _tgz({"package/package.json": b"{}", "package/cli.js": b"console.log(1)"})
    _fake(monkeypatch, _npm_routes(tar, scripts={"postinstall": "node setup.js", "prepare": "husky", "test": "jest"}))
    dest = fetch.fetch("npm:demo", tmp_path)
    assert (dest / "package" / "cli.js").is_file()
    src = (dest / ".candler-source.txt").read_text()
    assert "npm:demo@1.0.0" in src and "autorun postinstall: node setup.js" in src
    assert "jest" not in src and '"demo": "cli.js"' in src
    assert "autorun prepare" not in src and "git-or-local-install-only prepare: husky" in src


def test_npm_integrity_mismatch(monkeypatch, tmp_path):
    tar = _tgz({"package/a.js": b"1"})
    _fake(monkeypatch, _npm_routes(tar, integrity="sha512-AAAA"))
    with pytest.raises(IntegrityError):
        fetch.fetch("npm:demo@1.0.0", tmp_path)
    assert not (tmp_path / "quarantine").exists()


def test_npm_scoped_name_is_quoted(monkeypatch, tmp_path):
    tar = _tgz({"package/a.js": b"1"})
    r = _npm_routes(tar)
    r["https://registry.npmjs.org/@s%2Fdemo"] = r.pop("https://registry.npmjs.org/demo")
    seen = _fake(monkeypatch, r)
    dest = fetch.fetch("npm:@s/demo", tmp_path)
    assert seen[0] == "https://registry.npmjs.org/@s%2Fdemo"
    assert dest.name == "npm-s__demo-1.0.0"


def _pypi_routes(files):
    urls = []
    routes = {}
    for fn, data, kind in files:
        u = f"https://files.pythonhosted.org/packages/x/{fn}"
        urls.append({"filename": fn, "url": u, "packagetype": kind,
                     "digests": {"sha256": hashlib.sha256(data).hexdigest()}})
        routes[u] = data
    routes["https://pypi.org/pypi/demo/json"] = json.dumps({"info": {"version": "2.0"}, "urls": urls}).encode()
    return routes


def test_pypi_prefers_pure_wheel(monkeypatch, tmp_path):
    whl = _zip({"demo/__init__.py": "x = 1\n"})
    sdist = _tgz({"demo-2.0/setup.py": b"import os"})
    _fake(monkeypatch, _pypi_routes([("demo-2.0.tar.gz", sdist, "sdist"),
                                     ("demo-2.0-py3-none-any.whl", whl, "bdist_wheel")]))
    dest = fetch.fetch("pypi:demo", tmp_path)
    assert (dest / "demo" / "__init__.py").is_file()
    assert "file demo-2.0-py3-none-any.whl" in (dest / ".candler-source.txt").read_text()


def test_pypi_sdist_only_is_noted(monkeypatch, tmp_path):
    sdist = _tgz({"demo-2.0/setup.py": b"import os"})
    _fake(monkeypatch, _pypi_routes([("demo-2.0.tar.gz", sdist, "sdist")]))
    dest = fetch.fetch("pypi:demo", tmp_path)
    assert (dest / "demo-2.0" / "setup.py").is_file()
    assert "builds from source" in (dest / ".candler-source.txt").read_text()


def test_pypi_hash_mismatch(monkeypatch, tmp_path):
    r = _pypi_routes([("demo-2.0-py3-none-any.whl", _zip({"a.py": "1"}), "bdist_wheel")])
    r["https://files.pythonhosted.org/packages/x/demo-2.0-py3-none-any.whl"] = _zip({"a.py": "evil"})
    _fake(monkeypatch, r)
    with pytest.raises(IntegrityError):
        fetch.fetch("pypi:demo", tmp_path)


def test_zip_skips_links_and_rejects_escape(tmp_path):
    safe_extract_zip(_zip({"ok.py": "1"}, links=["link"]), tmp_path / "q")
    assert (tmp_path / "q" / "ok.py").is_file() and not (tmp_path / "q" / "link").exists()
    assert "link" in (tmp_path / "q" / ".candler-skipped.txt").read_text()
    with pytest.raises(UnsafeArchive):
        safe_extract_zip(_zip({"../evil.py": "1"}), tmp_path / "q2")


@pytest.mark.parametrize("url", ["http://pypi.org/x", "https://evil.example/x", "https://pypi.org.evil.example/x",
                                 "file:///etc/passwd"])
def test_only_registry_hosts(url):
    with pytest.raises(ValueError):
        fetch._get(url)
