# usage-monitor

Custom watchers and a query layer on top of [ActivityWatch](https://activitywatch.net/)
for personal computer-usage tracking. Eventual goal: feed the archive to an AI agent
that synthesizes SOPs from observed work.

ActivityWatch already covers active-window, AFK, and browser-URL tracking. This
project adds:

- `aw-watcher-shell` — tails shell history (bash/zsh/fish/PowerShell) and posts
  events to `aw-server` so commands live alongside the rest of your activity data.
- `agent_query` — a small library that turns the AW REST API into normalized
  sessions and merged timelines an LLM agent can read.

## Requirements

- ActivityWatch installed and `aw-server` reachable at `http://localhost:5600`.
- Python 3.11+.

## Install

```bash
pip install -e .
```

## Quick start

```bash
# 1. Confirm aw-server connectivity.
usage-monitor info

# 2. Run the shell watcher in the foreground.
usage-monitor shell-watcher

# 3. After it has run for a while, derive views:
usage-monitor sessions --since '7 days ago'
usage-monitor timeline --session <id>
usage-monitor top-apps --since today
```

## Shell history fidelity

| Shell | Per-command timestamps | Notes |
|---|---|---|
| zsh (`EXTENDED_HISTORY`) | yes | best fidelity |
| fish | yes | good fidelity |
| bash | only if `HISTTIMEFORMAT` set | otherwise stamped at ingest |
| PowerShell | no | stamped at ingest; shared across all sessions |

For real-time bash capture (rather than on-exit flushing) add
`PROMPT_COMMAND='history -a'` to your `~/.bashrc`.

## Configuration

See `config/default.yaml`. Copy `config/denylist.example.yaml` to
`config/denylist.yaml` and edit regexes to suppress sensitive commands.

## Layout

```
src/usage_monitor/
├── cli.py
├── config.py
├── aw_client.py
├── shell_watcher/         # custom watcher posting to aw-server
└── agent_query/           # read-side helpers over the AW REST API
```
