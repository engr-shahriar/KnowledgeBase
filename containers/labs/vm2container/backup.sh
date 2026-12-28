#!/usr/bin/env bash
# database dump ও PBX volume-এর backup
set -euo pipefail
cd "$(dirname "$0")"
umask 077
out=backup/$(date +%F-%H%M%S)
mkdir -p "$out"
docker compose exec -T db pg_dump -U shop -d shop -Fc > "$out/shop.dump"
docker compose exec -T pbx tar -C / -czf - var/lib/asterisk var/spool/asterisk > "$out/pbx.tar.gz"
ls -lh "$out"
