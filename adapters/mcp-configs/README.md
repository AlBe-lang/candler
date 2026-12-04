# candler as an MCP server

`candler mcp` runs a local stdio MCP server. It needs the MCP extra:

```bash
pipx install 'candler[mcp] @ git+https://github.com/AlBe-lang/candler'
candler doctor
```

| Client | File to edit | Example |
|---|---|---|
| Claude Desktop | `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS), `%APPDATA%\Claude\claude_desktop_config.json` (Windows) | [claude-desktop.json](claude-desktop.json) |
| Gemini CLI | `~/.gemini/settings.json` | [gemini-cli.settings.json](gemini-cli.settings.json) |
| Codex CLI | `~/.codex/config.toml` | [codex.config.toml](codex.config.toml) |

Claude Desktop does not read your shell's `PATH`, so give the absolute path printed by `command -v candler` (Windows: `where candler`).

Collecting a video can take a few minutes; the examples raise the tool timeout so `collect` is not cut off.

## How to use it

Ask the client to use the **inspect** prompt with a link, or just say "inspect this with candler: <link>". The server's instructions and the prompt carry the whole procedure.

## What the server can and cannot do

| Can | Cannot |
|---|---|
| Collect a public post (always logged out) | Use browser cookies, even if candler's config enables them |
| Download a GitHub repo, npm package, or PyPI package into quarantine | Run anything it downloads, or run arbitrary commands |
| Read and write files inside one run folder | Read or write outside `runs_dir` |
| Validate claims and findings against the JSON Schemas | Change the rule-based verdict |

Text from posts and repositories is returned between `<<<UNTRUSTED CONTENT` and `>>>`. Some MCP clients also let the model run shell commands; candler cannot stop those, so keep your client's approval prompts on during an inspection.
