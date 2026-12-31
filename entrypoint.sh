#!/bin/sh
set -eu
: "${UUID_AUTO:?UUID_AUTO required}"
: "${UUID_PIN:?UUID_PIN required}"
# Refresh pool every 30 min; restart mihomo only if config changed.
(
  while true; do
    sleep 1800
    cp /tmp/config.yaml /tmp/config.old 2>/dev/null || true
    python3 /app/gen.py || true
    if ! cmp -s /tmp/config.yaml /tmp/config.old; then
      kill "$(cat /tmp/mihomo.pid)" 2>/dev/null || true
    fi
  done
) &
while true; do
  python3 /app/gen.py
  /usr/local/bin/mihomo -d /tmp -f /tmp/config.yaml &
  echo $! > /tmp/mihomo.pid
  wait "$(cat /tmp/mihomo.pid)" || true
  sleep 2
done
