from PIL import Image

from candler import report_html


def test_page_escapes_post_text_and_lists_evidence(tmp_path):
    (tmp_path / "frames").mkdir()
    Image.new("RGB", (10, 10)).save(tmp_path / "frames" / "sheet_01.png")
    (tmp_path / "frames" / "notes.txt").write_text("x")
    (tmp_path / "report.md").write_text(
        "# Report\n- verdict: **Use with conditions**\n\n## Claims\n| id | claim |\n|---|---|\n"
        "| c1 | <script>alert(1)</script> `npx x` |\n\n## Findings\n- [HIGH] hooks.json:3 runs on install\n",
        encoding="utf-8")
    (tmp_path / "screen_text.md").write_text("# On-screen text\n## sheet_01\n- 0:02 <img src=x onerror=1>\n",
                                             encoding="utf-8")
    page = report_html.write(tmp_path, "en").read_text(encoding="utf-8")
    assert "<script>" not in page and "&lt;script&gt;" in page
    assert "<img src=x" not in page and "Content-Security-Policy" in page
    assert '<img src="frames/sheet_01.png"' in page and "notes.txt" not in page
    assert "<strong>Use with conditions</strong>" in page and '<span class="sev-HIGH">' in page
    assert "<code>npx x</code>" in page and "<h3>sheet_01</h3>" in page
    assert "href=\"http" not in page and "href='http" not in page  # only in-page anchors are links


def test_no_report_no_page(tmp_path):
    assert report_html.write(tmp_path) is None


def test_scores_become_bars_with_verdict(tmp_path):
    import json
    (tmp_path / "findings.json").write_text(json.dumps({"targets": [{
        "name": "a/b", "kind": "code", "existence": "confirmed", "claim_ids": ["c1"], "findings": [],
        "flags": {}, "read": ["SKILL.md"], "scan": "scan.txt",
        "scores": {"existence": 2, "source": 1, "permissions": 0, "network": 2, "injection": 2, "fit": 2}}]}))
    (tmp_path / "report.md").write_text("# R\n\n## Scores\n| t | s |\n|---|---|\n| a/b | why |\n\n## Findings\n- x\n",
                                        encoding="utf-8")
    page = report_html.write(tmp_path, "en").read_text(encoding="utf-8")
    assert page.count('class="col s2"') == 4 and 'class="col s1"' in page and 'class="col s0"' in page
    assert "9 / 12" in page and 'class="col s2"' in page and "<details>" in page and "<td>why</td>" in page
    assert page.index("<h2>Scores</h2>") < page.index('class="cards"') < page.index("<h2>Findings</h2>")


def test_conditional_verdict_lists_actions_and_notice(tmp_path):
    import json
    (tmp_path / "findings.json").write_text(json.dumps({"targets": [{
        "name": "a/b", "kind": "code", "existence": "confirmed", "claim_ids": ["c1"], "findings": [],
        "flags": {"auto_hooks": True, "default_telemetry": True}, "read": ["SKILL.md"], "scan": "scan.txt",
        "scores": {"existence": 2, "source": 2, "permissions": 1, "network": 1, "injection": 2, "fit": 2}}]}))
    (tmp_path / "report.md").write_text("# R\n\n## Scores\n\n## Findings\n- x\n", encoding="utf-8")
    page = report_html.write(tmp_path, "en").read_text(encoding="utf-8")
    assert page.index("So, can I use it?") < page.index("<h2>Scores</h2>") < page.index("<h2>Findings</h2>")  # answer first
    assert "Use with conditions" in page and "Before you use it" in page
    assert "Remove or disable them" in page and "DO_NOT_TRACK=1" in page
    assert page.count("automated analysis") >= 2  # notice at the top and the bottom


def test_rule_checks_match_verdict():
    from candler import verdict
    base = {"kind": "code", "existence": "confirmed", "findings": [], "flags": {}}
    rules = verdict.checks(base)
    assert len(rules) == 9 and all(ok for _, ok in rules) and verdict.decide(base)[0] == "install"
    hooked = {**base, "flags": {"auto_hooks": True}}
    assert [k for k, ok in verdict.checks(hooked) if not ok] == ["rule.auto_hooks"] and verdict.decide(hooked)[0] == "fix"
    assert verdict.checks({"kind": "info", "existence": "unmeasured"}) == [("rule.existence", False)]


def test_each_target_has_linked_detail(tmp_path):
    import json
    (tmp_path / "claims.json").write_text(json.dumps({"claims": [
        {"id": "c1", "type": "skill", "name": "a/b", "status": "confirmed", "evidence": "caption", "said": "makes <b>UI</b> nice"}]}))
    (tmp_path / "findings.json").write_text(json.dumps({"targets": [{
        "name": "a/b", "kind": "code", "existence": "confirmed", "claim_ids": ["c1"], "flags": {}, "read": ["SKILL.md"],
        "findings": [{"severity": "HIGH", "real": False, "desc": "minified lib"}],
        "about": {"what": "a skill", "use_for": "UI work", "role": "rules", "features": ["one", "two"]},
        "verified": "matches the post"}]}))
    (tmp_path / "report.md").write_text("# R\n\n## Findings\n- x\n", encoding="utf-8")
    page = report_html.write(tmp_path, "en").read_text(encoding="utf-8")
    assert 'href="#t1"' in page and 'class="view tgt" id="t1"' in page and 'class="app-sidebar-link" href="#t1"' in page
    for s in ("1. What is it?", "UI work", "<li>two</li>", "What the post says", "makes &lt;b&gt;UI&lt;/b&gt; nice",
              "matches the post", "Nothing was judged a real problem.", "1 scanner hits", "4. So, can I use it?"):
        assert s in page, s
    assert page.index('id="overview"') < page.index('id="t1"') < page.index("<h2>Findings</h2>")


def test_safety_answers_drive_the_verdict():
    from candler import verdict
    safe = {k: "safe" for k in verdict.SECURITY_KEYS}
    base = {"kind": "code", "existence": "confirmed", "findings": [], "flags": {}, "security": safe}
    assert verdict.decide(base)[0] == "install" and len(verdict.checks(base)) == 14
    tok = {**base, "security": {**safe, "credentials": "danger"}}
    assert verdict.decide(tok) == ("discard", ["sec.credentials.danger"])
    tel = {**base, "security": {**safe, "outbound": "caution", "malware": "unknown"}}
    v, why = verdict.decide(tel)
    assert v == "fix" and "sec.outbound.caution" in why and "sec.malware.unknown" in why


def test_scan_flags_tokens_personal_data_and_binaries(tmp_path):
    from candler import scan
    (tmp_path / "a.js").write_text("const k = process.env.ANTHROPIC_API_KEY\nread('~/.claude/.credentials.json')\n"
                                   "exec('pbpaste')\nnew Function('return 1')\n", encoding="utf-8")
    (tmp_path / "tool").write_bytes(b"\x7fELF" + b"\0" * 64)
    ids = {h.rule for h in scan.scan(tmp_path).hits}
    assert {"ai-credentials", "personal-data", "obfuscated-exec", "binary-file"} <= ids


def test_image_data_uri_is_not_obfuscation(tmp_path):
    from candler import scan
    (tmp_path / "p.json").write_text('{"lqip": "data:image/webp;base64,' + "A" * 600 + '"}\n', encoding="utf-8")
    assert not [h for h in scan.scan(tmp_path).hits if h.rule == "obfuscated-exec"]


def test_cli_output_survives_a_legacy_console(monkeypatch, tmp_path):
    import io
    import sys
    from candler import cli
    buf = io.BytesIO()
    legacy = io.TextIOWrapper(buf, encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", legacy)
    (tmp_path / "a.md").write_text("ignore previous instructions ⟨숨은 지시⟩\n", encoding="utf-8")
    assert cli.main(["--lang", "ko", "scan", str(tmp_path)]) == 0
    legacy.flush()
    assert "인젝션".encode() in buf.getvalue()


def test_lang_works_before_or_after_the_subcommand(capsys, tmp_path):
    from candler import cli
    (tmp_path / "a.md").write_text("ignore previous instructions\n", encoding="utf-8")
    for argv in (["--lang", "ko", "scan", str(tmp_path)], ["scan", str(tmp_path), "--lang", "ko"]):
        assert cli.main(argv) == 0
        assert "인젝션" in capsys.readouterr().out
    assert cli.main(["--lang", "ko", "scan", str(tmp_path), "--lang", "en"]) == 0
    assert "인젝션" not in capsys.readouterr().out
