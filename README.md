# skills

Agent skills for [Kiro](https://kiro.dev) and [Claude Code](https://claude.com/claude-code).
Each top-level directory with a `SKILL.md` is one skill:

| Skill | What it does |
|---|---|
| [`publish-report`](publish-report/SKILL.md) | Turns finished work into a self-contained HTML report, saves it to a local reports directory and serves it from a built-in web server, giving back a shareable URL. |

## Requirements

- Python 3.8+ (the `publish-report` scripts use only the standard library)
- `git`

## Install

Clone the repo once, then link each skill into the agent's skills directory.
Symlinks mean a `git pull` updates the installed skills.

```bash
git clone git@github.com:gwythaint/skills.git ~/src/skills
```

### Kiro

User-wide (every workspace):

```bash
mkdir -p ~/.kiro/skills
ln -s ~/src/skills/publish-report ~/.kiro/skills/publish-report
```

Single project only: link into `<project>/.kiro/skills/` instead.

### Claude Code

User-wide (every project):

```bash
mkdir -p ~/.claude/skills
ln -s ~/src/skills/publish-report ~/.claude/skills/publish-report
```

Single project only: link into `<project>/.claude/skills/` instead.

### Both at once

To link every skill in the repo into both agents:

```bash
cd ~/src/skills
for skill in */; do
  skill=${skill%/}
  [ -f "$skill/SKILL.md" ] || continue
  for dir in ~/.kiro/skills ~/.claude/skills; do
    mkdir -p "$dir"
    ln -sfn "$PWD/$skill" "$dir/$skill"
  done
done
```

If you'd rather not use symlinks (e.g. on Windows), copy the directory
(`cp -r publish-report ~/.claude/skills/`) and re-copy after updating.

## Verify

Start a new session (skills are discovered at startup), then:

- **Claude Code:** type `/publish-report` (it should autocomplete), or ask
  "what skills do you have?"
- **Kiro:** ask "what skills do you have?" — `publish-report` should be listed.

## Configure `publish-report`

Defaults: reports are saved to `~/reports` and served at
`http://127.0.0.1:8765/`. To change them, create
`~/.config/publish-report/config.json`:

```json
{
  "reports_dir": "~/reports",
  "base_url": "http://127.0.0.1:8765/",
  "bind": "",
  "manage_server": true
}
```

Check the effective settings and the server:

```bash
python3 ~/src/skills/publish-report/scripts/publish_report.py --config
python3 ~/src/skills/publish-report/scripts/serve_reports.py status
```

See [publish-report/SKILL.md](publish-report/SKILL.md#configuration) for the
environment variables, LAN sharing and a `systemd --user` unit that keeps the
server running across reboots.

## Update / uninstall

```bash
git -C ~/src/skills pull                                      # update
rm ~/.kiro/skills/publish-report ~/.claude/skills/publish-report  # uninstall
```
