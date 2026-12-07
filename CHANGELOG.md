# Changelog

## 0.1.0 (2026-12-04)
- `candler collect`: Instagram Reels, carousels, and image posts; YouTube Shorts and long-form; TikTok (less tested). Captions, subtitles, comments, and contact sheets of what is on screen. Image cards come in at full size without login.
- `ads.json`: SponsorBlock sponsor segments on YouTube (looked up by a 4-character hash prefix of the video ID), paid-promotion disclosures, product promotion, and affiliate links in the caption, the creator's comments, and subtitles.
- `candler fetch-repo`: GitHub repositories, `npm:<name>[@ver]`, and `pypi:<name>[==ver]` into a quarantine folder without running anything; registry hashes checked, install-time scripts recorded.
- `candler scan`, `verdict`, `check`, `report`, `doctor`.
- No-exec invariant enforced by tests: only `_exec.py` starts processes, and only ffmpeg, ffprobe, and git.
- Claude Code plugin: `candler` skill, `candler-inspector` subagent, `candler guard` PreToolUse hook.
- `candler mcp` (extra `candler[mcp]`): stdio MCP server with run-folder-only paths, no cookies, and schema-checked `write_claims` / `write_findings`.
- JSON Schemas for claims.json and findings.json; shared `skills/candler/SKILL.md` for other local agents; MCP config examples.
- Korean and English messages and reports.
- `report.html` on `candler check` PASS: an app-style page with no scripts. A sidebar lists every inspected tool; each opens its own view (what it is, what the post says vs what was found, security check, can I use it). An overview shows verdict counts in colour and one box per tool with the share of verdict rules passed. Score columns rise with a rubric on hover; evidence and the full report have their own views; the side panel lists every post checked so far. A notice says the report is the user's AI agent's analysis and the decision rests with the user.
- Safety check in findings.json (`security`: personal data, credentials and tokens, runs on install, malware, outbound), required for code targets and applied by the verdict rules: danger → discard, caution or unknown → use with conditions.
- Scan rules for AI tokens and API keys, personal data, obfuscated or download-and-run code, and executables or archives the scan cannot read.
- `about`, `verified`, and `said` fields so each tool is described in plain words; a 0–2 rubric for the reference scores.
- The "use with fixes" verdict is now called "use with conditions".
- `--lang` also works after the subcommand (`candler check <run> --lang ko`).
- The `candler-inspector` subagent returns the filled-in report as text; the main conversation saves `report.md` and reruns `candler check` to build `report.html`, since Claude Code does not let subagents write report files.
