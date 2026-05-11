from __future__ import annotations

import argparse
import json
import logging
import sys

from . import __version__
from .agent_query import list_sessions, timeline, top_apps
from .agent_query._time import parse_when
from .aw_client import AWClient, AWClientError
from .config import load_config
from .shell_watcher.runner import ShellWatcherRunner


def _setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def _cmd_info(args, cfg) -> int:
    client = AWClient(cfg.aw_server.base_url, cfg.aw_server.client_name)
    try:
        info = client.info()
        buckets = client.list_buckets()
    except AWClientError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(json.dumps({"info": info, "buckets": sorted(buckets.keys())}, indent=2))
    return 0


def _cmd_shell_watcher(args, cfg) -> int:
    runner = ShellWatcherRunner(cfg)
    runner.run()
    return 0


def _cmd_sessions(args, cfg) -> int:
    client = AWClient(cfg.aw_server.base_url, cfg.aw_server.client_name)
    start = parse_when(args.since)
    end = parse_when(args.until)
    sessions = list_sessions(
        client, start, end,
        gap_seconds=cfg.agent_query.session_gap_seconds,
    )
    print(json.dumps([s.to_dict() for s in sessions], indent=2))
    return 0


def _cmd_timeline(args, cfg) -> int:
    client = AWClient(cfg.aw_server.base_url, cfg.aw_server.client_name)
    if args.session is not None:
        sessions = list_sessions(
            client, parse_when(args.since), parse_when(args.until),
            gap_seconds=cfg.agent_query.session_gap_seconds,
        )
        match = next((s for s in sessions if s.id == args.session), None)
        if match is None:
            print(f"error: session {args.session} not found in range", file=sys.stderr)
            return 1
        start = parse_when(match.start)
        end = parse_when(match.end)
    else:
        start = parse_when(args.since)
        end = parse_when(args.until)
    items = timeline(client, start, end)
    print(json.dumps([i.to_dict() for i in items], indent=2))
    return 0


def _cmd_top_apps(args, cfg) -> int:
    client = AWClient(cfg.aw_server.base_url, cfg.aw_server.client_name)
    rows = top_apps(client, parse_when(args.since), parse_when(args.until))
    print(json.dumps(rows, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="usage-monitor")
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("info", help="Show aw-server info and bucket list.")

    sub.add_parser("shell-watcher", help="Run the shell-history watcher in the foreground.")

    s_sessions = sub.add_parser("sessions", help="List sessions derived from AFK events.")
    s_sessions.add_argument("--since", default="7 days ago")
    s_sessions.add_argument("--until", default="now")

    s_tl = sub.add_parser("timeline", help="Merged window+web+shell+afk events.")
    s_tl.add_argument("--since", default="today")
    s_tl.add_argument("--until", default="now")
    s_tl.add_argument("--session", type=int, default=None,
                      help="Use a session id from `sessions` instead of --since/--until.")

    s_top = sub.add_parser("top-apps", help="Per-app active time (window events filtered by not-afk).")
    s_top.add_argument("--since", default="today")
    s_top.add_argument("--until", default="now")

    args = p.parse_args(argv)
    _setup_logging(args.verbose)
    cfg = load_config()

    handlers = {
        "info": _cmd_info,
        "shell-watcher": _cmd_shell_watcher,
        "sessions": _cmd_sessions,
        "timeline": _cmd_timeline,
        "top-apps": _cmd_top_apps,
    }
    return handlers[args.cmd](args, cfg)


if __name__ == "__main__":
    sys.exit(main())
