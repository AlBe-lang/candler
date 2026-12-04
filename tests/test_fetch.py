import io
import os
import stat
import tarfile

import pytest

from candler.fetch import UnsafeArchive, parse_github, safe_extract


def _tar(entries):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tf:
        for name, kind, data in entries:
            ti = tarfile.TarInfo(name)
            if kind == "file":
                ti.size = len(data)
                ti.mode = 0o755
                tf.addfile(ti, io.BytesIO(data))
            elif kind == "dir":
                ti.type = tarfile.DIRTYPE
                tf.addfile(ti)
            elif kind == "sym":
                ti.type = tarfile.SYMTYPE
                ti.linkname = data
                tf.addfile(ti)
            elif kind == "fifo":
                ti.type = tarfile.FIFOTYPE
                tf.addfile(ti)
    return buf.getvalue()


def test_extracts_files_without_exec_bits(tmp_path):
    safe_extract(_tar([("pkg", "dir", None), ("pkg/run.sh", "file", b"echo hi\n")]), tmp_path / "q")
    f = tmp_path / "q" / "pkg" / "run.sh"
    assert f.read_bytes() == b"echo hi\n"
    assert not os.stat(f).st_mode & (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


@pytest.mark.parametrize("name", ["../evil.txt", "a/../../evil.txt", "/etc/evil", "C:/evil.txt"])
def test_rejects_path_escape(tmp_path, name):
    with pytest.raises(UnsafeArchive):
        safe_extract(_tar([(name, "file", b"x")]), tmp_path / "q")
    assert not (tmp_path / "evil.txt").exists()


def test_skips_links_and_devices(tmp_path):
    safe_extract(_tar([("ok.txt", "file", b"ok"), ("link", "sym", "/etc/passwd"), ("pipe", "fifo", None)]),
                 tmp_path / "q")
    q = tmp_path / "q"
    assert (q / "ok.txt").exists() and not (q / "link").exists() and not (q / "pipe").exists()
    assert "link" in (q / ".candler-skipped.txt").read_text()


def test_parse_github():
    assert parse_github("https://github.com/example-org/example-skill") == ("example-org", "example-skill")
    assert parse_github("github.com/a-b/c.d.git") == ("a-b", "c.d")
    with pytest.raises(ValueError):
        parse_github("https://gitlab.com/a/b")
