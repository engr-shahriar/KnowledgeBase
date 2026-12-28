#!/usr/bin/env bash
# প্রতি রাতে: config + database + voicemail। cron: 30 2 * * * root /usr/local/sbin/fs-backup.sh
set -euo pipefail
D=${1:-/var/backups/freeswitch}; KEEP=${KEEP:-14}
umask 077
mkdir -p "$D"
W=$(mktemp -d)
trap 'find "$W" -delete' EXIT
for db in /var/lib/freeswitch/db/*.db; do
  [ -f "$db" ] && sqlite3 "$db" ".backup '$W/$(basename "$db")'"      # চলমান DB-র নিরাপদ copy
done
F="$D/fs-$(date +%Y%m%d-%H%M%S).tar.gz"
tar -czf "$F" --ignore-failed-read -C / etc/freeswitch usr/share/freeswitch/scripts \
    var/lib/freeswitch/storage -C "$W" .
tar -tzf "$F" >/dev/null && echo "ঠিক আছে: $F ($(du -h "$F" | cut -f1))"
find "$D" -name 'fs-*.tar.gz' -mtime +"$KEEP" -delete
