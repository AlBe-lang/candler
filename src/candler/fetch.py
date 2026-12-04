"""`candler fetch-repo`: bring code into quarantine without running any of it.

GitHub: clone with hooks off, no submodules, no checkout (so no checkout
filters or LFS smudge run), then unpack HEAD through `git archive` and our own
safe extractor.

npm / PyPI: read the registry JSON, download the published tarball or wheel
directly (never `npm` or `pip`, so no install scripts or build backends run),
check its published hash, and unpack it with the same safe extractor.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import shutil
import stat
import tarfile
import tempfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

from candler import _exec

MAX_FILES = 20000
MAX_BYTES = 300 * 1024 * 1024
GITHUB = re.compile(r"^(?:https?://)?(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$")


NPM_NAME = re.compile(r"^(?:@[a-z0-9][a-z0-9._~-]*/)?[a-z0-9][a-z0-9._~-]*$")
PYPI_NAME = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?$")
VERSION = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+_-]*$")
ALLOWED_HOSTS = frozenset({"registry.npmjs.org", "pypi.org", "files.pythonhosted.org"})
NPM_AUTORUN = ("preinstall", "install", "postinstall")  # run on `npm install <pkg>` from the registry
NPM_GIT_ONLY = ("prepare",)  # runs only for git or local-folder installs


class UnsafeArchive(ValueError):
    pass


class IntegrityError(ValueError):
    pass


def parse_github(source: str) -> tuple[str, str]:
    m = GITHUB.match(source.strip())
    if not m:
        raise ValueError(f"not a GitHub repository URL: {source}")
    return m.group(1), m.group(2)


def _target(root: Path, name: str) -> Path:
    p = PurePosixPath(name.replace("\\", "/"))
    drive_like = bool(p.parts) and ":" in p.parts[0]
    if p.is_absolute() or ".." in p.parts or drive_like:
        raise UnsafeArchive(f"path escape: {name}")
    target = (root / Path(*p.parts)).resolve()
    if target != root and root not in target.parents:
        raise UnsafeArchive(f"path escape: {name}")
    return target


def _write(src, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "wb") as out:
        shutil.copyfileobj(src, out)
    os.chmod(target, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)


def safe_extract(tar_bytes: bytes, dest: Path) -> list[str]:
    """Extract regular files and directories only. Rejects path escapes, links, devices,
    and archives that are too large. Every extracted file loses its execute bits."""
    dest.mkdir(parents=True, exist_ok=True)
    root = dest.resolve()
    written: list[str] = []
    total = 0
    skipped: list[str] = []
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:*") as tf:
        members = tf.getmembers()
        if len(members) > MAX_FILES:
            raise UnsafeArchive(f"too many entries: {len(members)}")
        for m in members:
            name = m.name
            target = _target(root, name)
            if m.issym() or m.islnk() or not (m.isfile() or m.isdir()):
                skipped.append(name)
                continue
            if m.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            total += m.size
            if total > MAX_BYTES:
                raise UnsafeArchive("archive larger than limit")
            src = tf.extractfile(m)
            if src is None:
                continue
            _write(src, target)
            written.append(name)
    if skipped:
        (dest / ".candler-skipped.txt").write_text("\n".join(skipped) + "\n", encoding="utf-8")
    return written


def fetch_github(source: str, run: Path) -> Path:
    owner, repo = parse_github(source)
    dest = run / "quarantine" / repo
    if dest.exists():
        shutil.rmtree(dest)
    with tempfile.TemporaryDirectory(prefix="candler-") as tmp:
        hooks = Path(tmp) / "no-hooks"
        hooks.mkdir()
        gitdir = Path(tmp) / "repo"
        r = _exec.run(["git", "-c", f"core.hooksPath={hooks}", "-c", "protocol.file.allow=never",
                       "-c", "core.symlinks=false", "clone", "--quiet", "--depth", "1", "--no-recurse-submodules",
                       "--no-checkout", f"https://github.com/{owner}/{repo}.git", str(gitdir)], timeout=600)
        if r.returncode != 0:
            raise RuntimeError((r.stderr or b"").decode(errors="replace").strip() or "git clone failed")
        head = _exec.run(["git", "-C", str(gitdir), "rev-parse", "HEAD"], timeout=60).stdout.decode().strip()
        arc = _exec.run(["git", "-C", str(gitdir), "-c", f"core.hooksPath={hooks}", "archive",
                         "--format=tar", "HEAD"], timeout=600)
        if arc.returncode != 0:
            raise RuntimeError("git archive failed")
        safe_extract(arc.stdout, dest)
    (dest / ".candler-source.txt").write_text(f"https://github.com/{owner}/{repo}\ncommit {head}\n", encoding="utf-8")
    return dest


def safe_extract_zip(zip_bytes: bytes, dest: Path) -> list[str]:
    """Same rules as safe_extract, for wheels and zip files."""
    dest.mkdir(parents=True, exist_ok=True)
    root = dest.resolve()
    written: list[str] = []
    skipped: list[str] = []
    total = 0
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        infos = zf.infolist()
        if len(infos) > MAX_FILES:
            raise UnsafeArchive(f"too many entries: {len(infos)}")
        for i in infos:
            target = _target(root, i.filename)
            mode = i.external_attr >> 16
            if stat.S_IFMT(mode) and not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
                skipped.append(i.filename)
                continue
            if i.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            total += i.file_size
            if total > MAX_BYTES:
                raise UnsafeArchive("archive larger than limit")
            with zf.open(i) as src:
                _write(src, target)
            written.append(i.filename)
    if skipped:
        (dest / ".candler-skipped.txt").write_text("\n".join(skipped) + "\n", encoding="utf-8")
    return written


class _AllowlistRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _check_url(url: str) -> None:
    u = urllib.parse.urlsplit(url)
    if u.scheme != "https" or u.hostname not in ALLOWED_HOSTS:
        raise ValueError(f"host not allowed: {url}")


def _get(url: str, max_bytes: int = MAX_BYTES) -> bytes:
    """HTTPS GET from a registry host only. No cookies, no credentials."""
    _check_url(url)
    opener = urllib.request.build_opener(_AllowlistRedirect)
    req = urllib.request.Request(url, headers={"User-Agent": "candler", "Accept": "application/json, */*"})
    with opener.open(req, timeout=120) as r:
        data = r.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise UnsafeArchive(f"download larger than limit: {url}")
    return data


def _fresh(dest: Path) -> Path:
    if dest.exists():
        shutil.rmtree(dest)
    return dest


def parse_package(source: str) -> tuple[str, str, str | None]:
    """'npm:name@1.2.3' / 'pypi:name==1.2.3' -> (registry, name, version or None)."""
    s = source.strip()
    if s.startswith("npm:"):
        body = s[4:]
        at = body.rfind("@")
        name, ver = (body[:at], body[at + 1:]) if at > 0 else (body, None)
        if not NPM_NAME.match(name) or (ver is not None and not VERSION.match(ver)):
            raise ValueError(f"not an npm package spec: {source}")
        return "npm", name, ver
    if s.startswith("pypi:"):
        name, _, ver = s[5:].partition("==")
        if not PYPI_NAME.match(name) or (ver and not VERSION.match(ver)):
            raise ValueError(f"not a PyPI package spec: {source}")
        return "pypi", name, ver or None
    raise ValueError(f"unknown source: {source}")


def fetch_npm(name: str, version: str | None, run: Path) -> Path:
    meta = json.loads(_get(f"https://registry.npmjs.org/{urllib.parse.quote(name, safe='@')}", 50 * 1024 * 1024))
    ver = version or meta.get("dist-tags", {}).get("latest")
    vmeta = meta.get("versions", {}).get(ver)
    if not vmeta:
        raise ValueError(f"npm:{name}: version not found: {ver}")
    dist = vmeta.get("dist", {})
    data = _get(dist["tarball"])
    integ = dist.get("integrity", "")
    if integ.startswith("sha512-"):
        if base64.b64encode(hashlib.sha512(data).digest()).decode() != integ[7:]:
            raise IntegrityError(f"npm:{name}@{ver}: sha512 does not match the registry")
    elif dist.get("shasum"):
        if hashlib.sha1(data).hexdigest() != dist["shasum"]:
            raise IntegrityError(f"npm:{name}@{ver}: sha1 does not match the registry")
    else:
        raise IntegrityError(f"npm:{name}@{ver}: registry publishes no hash")
    dest = _fresh(run / "quarantine" / f"npm-{name.lstrip('@').replace('/', '__')}-{ver}")
    safe_extract(data, dest)
    all_scripts = vmeta.get("scripts") or {}
    scripts = {k: v for k, v in all_scripts.items() if k in NPM_AUTORUN}
    lines = [f"npm:{name}@{ver}", f"tarball {dist['tarball']}", f"integrity {integ or 'sha1-' + dist.get('shasum', '')}",
             f"latest {meta.get('dist-tags', {}).get('latest')}"]
    lines += [f"autorun {k}: {v}" for k, v in scripts.items()] or ["autorun none"]
    lines += [f"git-or-local-install-only {k}: {v}" for k, v in all_scripts.items() if k in NPM_GIT_ONLY]
    if vmeta.get("bin"):
        lines.append(f"bin {json.dumps(vmeta['bin'], ensure_ascii=False)}")
    if vmeta.get("deprecated"):
        lines.append(f"deprecated {vmeta['deprecated']}")
    (dest / ".candler-source.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dest


def _pick_pypi_file(files: list[dict]) -> dict:
    """What pip would most likely install on any machine: a pure wheel, else the sdist, else any wheel."""
    wheels = [f for f in files if f.get("packagetype") == "bdist_wheel"]
    for f in wheels:
        if f["filename"].endswith("-none-any.whl"):
            return f
    for f in files:
        if f.get("packagetype") == "sdist":
            return f
    if wheels:
        return wheels[0]
    raise ValueError("no downloadable files")


def fetch_pypi(name: str, version: str | None, run: Path) -> Path:
    path = f"{name}/{version}" if version else name
    meta = json.loads(_get(f"https://pypi.org/pypi/{urllib.parse.quote(path)}/json", 50 * 1024 * 1024))
    ver = meta["info"]["version"]
    f = _pick_pypi_file(meta.get("urls", []))
    data = _get(f["url"])
    want = (f.get("digests") or {}).get("sha256")
    if not want or hashlib.sha256(data).hexdigest() != want:
        raise IntegrityError(f"pypi:{name}=={ver}: sha256 does not match the registry")
    dest = _fresh(run / "quarantine" / f"pypi-{name}-{ver}")
    if f["filename"].endswith((".whl", ".zip")):
        safe_extract_zip(data, dest)
    else:
        safe_extract(data, dest)
    lines = [f"pypi:{name}=={ver}", f"file {f['filename']}", f"url {f['url']}", f"sha256 {want}",
             "files " + ", ".join(x["filename"] for x in meta.get("urls", []))]
    if f.get("packagetype") == "sdist":
        lines.append("note: no pure wheel; installing builds from source (setup.py / build backend runs)")
    if any(x.get("yanked") for x in meta.get("urls", [])):
        lines.append("yanked true")
    (dest / ".candler-source.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dest


def fetch(source: str, run: Path) -> Path:
    if source.startswith(("npm:", "pypi:")):
        reg, name, ver = parse_package(source)
        return (fetch_npm if reg == "npm" else fetch_pypi)(name, ver, run)
    return fetch_github(source, run)
