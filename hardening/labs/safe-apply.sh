#!/usr/bin/env bash
# safe-apply.sh: firewall বদলান, কিন্তু "হ্যাঁ" না বললে আগের অবস্থা ফিরে আসে।
# SSH কেটে গেলে আপনি "হ্যাঁ" লিখতে পারবেন না, তাই নিজে থেকেই পুরনো firewall ফিরবে।
#
# ব্যবহার: sudo bash safe-apply.sh [-t সেকেন্ড] -- <command...>
# উদাহরণ:  sudo bash safe-apply.sh -t 60 -- nft -f /etc/nftables.conf
set -uo pipefail
WAIT=60
[ "${1:-}" = "-t" ] && { WAIT=$2; shift 2; }
[ "${1:-}" = "--" ] && shift
[ $# -gt 0 ] || { grep '^# ব্যবহার' "$0"; exit 2; }
[ "$(id -u)" -eq 0 ] || { echo "sudo দিয়ে চালান"; exit 2; }

DIR=$(mktemp -d /root/fw-backup.XXXXXX)
BACKUP=$DIR/before.nft
{ echo "flush ruleset"; nft list ruleset; } >"$BACKUP" || { echo "Backup নেওয়া গেল না, থামলাম।"; exit 1; }
nft -c -f "$BACKUP" || { echo "এই backup ফেরত বসানো যাবে না, তাই কিছু বদলালাম না।"; exit 1; }

# আলাদা process, terminal মরলেও বেঁচে থাকে
setsid bash -c "sleep $WAIT; [ -e '$DIR/ok' ] || { nft -f '$BACKUP'; logger -t safe-apply 'firewall rolled back'; touch '$DIR/rolled-back'; }" </dev/null >/dev/null 2>&1 &

if ! "$@"; then
  echo "Command ব্যর্থ। আগের firewall ফেরত বসাচ্ছি।"
  touch "$DIR/ok"; nft -f "$BACKUP"; exit 1
fi
echo "নতুন firewall চালু। এখন *আরেকটা* terminal থেকে নতুন SSH login পরীক্ষা করুন।"
if read -r -t "$((WAIT - 2))" -p "সব ঠিক? রাখতে 'yes' লিখুন (${WAIT}s): " a && [ "$a" = yes ]; then
  touch "$DIR/ok"; echo "রাখা হলো। পুরনোটা আছে: $BACKUP"
else
  echo; echo "'yes' পাইনি। আগের firewall ফেরত বসালাম।"
  touch "$DIR/ok"; nft -f "$BACKUP"; exit 1
fi
