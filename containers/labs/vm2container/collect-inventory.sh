#!/usr/bin/env bash
# পুরনো VM-এ চালান: কী কী চলছে তার তালিকা। কিছু বদলায় না।
# ব্যবহার: sudo ./collect-inventory.sh > inventory.txt
set -uo pipefail
run() { printf '\n===== %s =====\n' "$*"; "$@" 2>&1 || true; }
run cat /etc/os-release
run nproc
run free -h
run df -hT
run systemctl list-units --type=service --state=running --no-pager
run ss -tulpn
run crontab -l
run ls /etc/cron.d
run systemctl list-timers --no-pager
run ip -br addr
run du -sh /var/www /var/lib/postgresql /var/lib/mysql /var/lib/asterisk /var/spool/asterisk
