# Manual smoke test (Linux)

Requires `aw-server` running at `http://localhost:5600`.

```bash
# install
pip install -e .

# 1. Connectivity
usage-monitor info
# expect: aw-server info + a buckets list including aw-watcher-window_<host> and aw-watcher-afk_<host>

# 2. Shell watcher (foreground)
usage-monitor -v shell-watcher &
WATCHER_PID=$!
echo "planverify_$(date +%s)"
sleep 4
curl -s "http://localhost:5600/api/0/buckets/aw-watcher-shell_$(hostname)/events?limit=5" | python3 -m json.tool

kill $WATCHER_PID

# 3. Sessions / timeline / top-apps
usage-monitor sessions --since '7 days ago'
usage-monitor timeline --since today | head -40
usage-monitor top-apps --since today
```

If `top-apps` returns an empty list, confirm `aw-watcher-window` is running on
the same host and has produced events (visible via `usage-monitor info`).
