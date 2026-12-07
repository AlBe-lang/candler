import json

import pytest

from candler import report, runs
from candler.check import check

FLAGS = {"overbroad_permission": False, "unpinned_global_install": True, "env_conflict": True,
         "auto_hooks": False, "default_telemetry": False, "unverifiable_binary": False}


SAFE = {k: "safe" for k in ("personal_data", "credentials", "install_exec", "malware", "outbound")}


def _state(run):
    runs.write_json(run / "state.json", {"url": "https://example.com/p/1", "collect": {"status": "done"}})


def _full_run(tmp_path, lang="en"):
    run = tmp_path / "20261202-ig-ABC"
    (run / "frames").mkdir(parents=True)
    _state(run)
    (run / "frames" / "sheet_01.png").write_bytes(b"png")
    (run / "screen_text.md").write_text("# On-screen text\n- sheet_01: install line\n- a\n- b\n", encoding="utf-8")
    runs.write_json(run / "claims.json", {"claims": [
        {"id": "c1", "type": "skill", "status": "partial", "evidence": "caption / sheet_01"}]})
    (run / "scan-x.txt").write_text("### [INFO]\n", encoding="utf-8")
    runs.write_json(run / "findings.json", {"targets": [{
        "name": "example/skill", "kind": "code", "claim_ids": ["c1"], "existence": "partial", "findings": [],
        "flags": FLAGS, "security": SAFE, "scan": "scan-x.txt", "install_analysis": "skills/x only, -g, unpinned",
        "read": ["SKILL.md"], "scores": dict(existence=2, source=1, permissions=2, network=2, injection=2, fit=1)}]})
    md = report.skeleton(run, lang).replace("## What could not be verified\n- ", "## What could not be verified\n- dynamic run")
    md = md.replace("## 검증하지 못한 것\n- ", "## 검증하지 못한 것\n- 동적 실행")
    (run / "report.md").write_text(md, encoding="utf-8")
    (tmp_path / "index.md").write_text(f"| 2026-12-02 | x | fix | {run.name}/report.md |\n", encoding="utf-8")
    return run


@pytest.mark.parametrize("lang", ["en", "ko"])
def test_full_run_passes(tmp_path, lang):
    oks, fails = check(_full_run(tmp_path, lang), lang)
    assert fails == [], fails
    assert len(oks) >= 20


def test_collect_only_fails_with_specific_items(tmp_path):
    run = tmp_path / "r"
    (run / "frames").mkdir(parents=True)
    _state(run)
    (run / "frames" / "sheet_01.png").write_bytes(b"png")
    (run / "screen_text.md").write_text("# On-screen text\n<!-- template -->\n", encoding="utf-8")
    _, fails = check(run, "en")
    text = " | ".join(fails)
    for part in ("screen_text.md is empty", "sheet_01", "claims.json missing", "findings.json missing",
                 "report.md missing", "index.md"):
        assert part in text, part


def test_report_without_computed_verdict_fails(tmp_path):
    run = _full_run(tmp_path)
    md = (run / "report.md").read_text(encoding="utf-8").replace("Use with conditions", "Looks fine")
    (run / "report.md").write_text(md, encoding="utf-8")
    _, fails = check(run, "en")
    assert any("computed verdict" in f for f in fails)


def test_not_applicable_path(tmp_path):
    run = tmp_path / "r"
    run.mkdir()
    _state(run)
    runs.write_json(run / "claims.json", {"claims": [], "not_applicable": "No AI technique: caption, 39 subtitle lines, sheet_01"})
    (run / "report.md").write_text(report.skeleton(run, "en"), encoding="utf-8")
    (tmp_path / "index.md").write_text(f"{run.name}\n", encoding="utf-8")
    oks, fails = check(run, "en")
    assert fails == [] and len(oks) == 5


def test_skeleton_contains_verdict_and_sections(tmp_path):
    run = _full_run(tmp_path)
    md = report.skeleton(run, "en")
    for s in ("## Claims", "## Scores", "## Findings", "## Where it fits", "## How to install",
              "## What could not be verified", "Use with conditions"):
        assert s in md
    assert "조건부 사용" in report.skeleton(run, "ko")
    json.loads((run / "verdict.json").read_text())


def test_code_target_needs_safety_check(tmp_path):
    run = _full_run(tmp_path)
    fd = runs.read_json(run / "findings.json")
    del fd["targets"][0]["security"]
    runs.write_json(run / "findings.json", fd)
    _, fails = check(run)
    assert any("security" in f for f in fails)
