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
    assert "<a " not in page  # nothing from the post becomes a link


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
    assert page.count('class="bar s2"') == 4 and 'class="bar s1"' in page and 'class="bar s0"' in page
    assert "9 / 12" in page and "<details>" in page and "<td>why</td>" in page
    assert page.index("<h2>Scores</h2>") < page.index('class="cards"') < page.index("<h2>Findings</h2>")


def test_conditional_verdict_lists_actions_and_notice(tmp_path):
    import json
    (tmp_path / "findings.json").write_text(json.dumps({"targets": [{
        "name": "a/b", "kind": "code", "existence": "confirmed", "claim_ids": ["c1"], "findings": [],
        "flags": {"auto_hooks": True, "default_telemetry": True}, "read": ["SKILL.md"], "scan": "scan.txt",
        "scores": {"existence": 2, "source": 2, "permissions": 1, "network": 1, "injection": 2, "fit": 2}}]}))
    (tmp_path / "report.md").write_text("# R\n\n## Scores\n\n## Findings\n- x\n", encoding="utf-8")
    page = report_html.write(tmp_path, "en").read_text(encoding="utf-8")
    assert page.index("So, can I use it?") < page.index("<h1>R</h1>")  # answer first, evidence after
    assert "Use with conditions" in page and "Before you use it" in page
    assert "Remove or disable them" in page and "DO_NOT_TRACK=1" in page
    assert page.count("automated analysis") == 2  # notice at the top and the bottom
