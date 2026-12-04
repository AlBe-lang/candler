# Security policy

`candler` is a security tool, so a bug that lets inspected content run code, escape the quarantine folder, or steer the agent is treated as a vulnerability.

## Reporting a vulnerability

Please report privately through GitHub: **Security → Report a vulnerability** on this repository ([direct link](https://github.com/AlBe-lang/candler/security/advisories/new)). Do not open a public issue for an unfixed vulnerability.

Include the `candler` version (`candler doctor`), your OS, and the smallest post, repository, package, or archive that reproduces the problem.

## In scope

- Anything that makes `candler` execute code from a post, repository, or package.
- Archive extraction that writes outside the quarantine folder, follows links, or keeps executable bits.
- Network requests to hosts outside the documented ones, or cookies used without the user's opt-in.
- MCP tools reading or writing outside the run folder.
- Ways around the Claude Code guard hook during an inspection.
- Prompt-injection content that changes the computed verdict.

## Out of scope

- Malware that static inspection cannot see (see Limitations in the README).
- The model's own judgment of on-screen text or findings.
- Issues in yt-dlp, ffmpeg, git, or the MCP SDK themselves; please report those upstream.

## Supported versions

Only the latest release receives fixes.
