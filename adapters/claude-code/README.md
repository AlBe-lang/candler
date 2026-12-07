# candler for Claude Code

Inspect an AI tool you saw on Instagram, YouTube, or TikTok before you install it. Paste the link and ask whether it is real, safe, or worth installing. The plugin collects the post, checks its claims, fetches the code it points to into a quarantine folder without running it, scans that code statically, and gives a rule-based verdict: **Install as-is**, **Use with conditions**, or **Discard**. The result is an HTML report with the evidence.

The verdict is your AI agent's analysis of public material. Read the report and decide for yourself.

## Requirements

The plugin drives the `candler` command-line tool, which you install separately (Python 3.11+, with `ffmpeg` and `git` on your PATH):

```bash
pipx install candler
candler doctor
```

## What the plugin contains

- **`candler` skill**: the inspection procedure. In the main conversation it hands the link to the subagent, saves the report the subagent returns, and opens it.
- **`candler-inspector` subagent**: runs the inspection so screenshots and scan output stay out of your main conversation. It installs nothing.
- **Guard hook** (`PreToolUse` on Bash, Write, Edit, MultiEdit, NotebookEdit): runs `candler guard` if the CLI is installed, and does nothing otherwise. While an inspection is running (6 hours at most by default), it blocks commands that would run the inspected code, such as `npx`, `pip install`, `curl | sh`, `git clone`, executing files in quarantine, and writes outside candler's runs folder. When no inspection is running it allows everything.

## What it runs, sends, and fetches

- Nothing in the inspected code is executed. Code is downloaded and read as text.
- The CLI downloads the post you give it (through yt-dlp), and the code or packages it points to from GitHub, the npm registry, or PyPI.
- On YouTube it asks SponsorBlock (`sponsor.ajay.app`) for sponsor segments using only a 4-character hash prefix of the video ID.
- No telemetry. Browser login cookies are off by default and are used only if you turn them on in candler's config with a dedicated browser profile.
- All files are written to candler's runs folder on your machine.

Source, full documentation, and the MCP server for other agents: https://github.com/AlBe-lang/candler

## License

MIT
