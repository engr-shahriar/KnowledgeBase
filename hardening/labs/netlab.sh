#!/usr/bin/env bash
# netlab.sh: এক Linux machine-এর ভেতরেই ৪টা ছোট "কম্পিউটার" (network namespace)।
# এখানে firewall ভাঙলেও আসল server-এর কিছু হয় না, SSH-ও কাটে না।
#
#   hacker 198.51.100.66 ─┐
#                         ├─ switch ─ [wan0 198.51.100.20] server [lan0 10.0.0.1] ─ db 10.0.0.50
#   office 198.51.100.10 ─┘
#
# ব্যবহার: sudo bash netlab.sh up | test | status | reset | down
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "sudo দিয়ে চালান"; exit 1; }
HERE=$(cd "$(dirname "$0")" && pwd)
NS="hl-switch hl-hacker hl-office hl-server hl-db"
RUN=/run/hardening-lab
V6=no; [ -d /proc/sys/net/ipv6 ] && V6=yes     # kernel-এ IPv6 না থাকলে শুধু IPv4 lab

link() {  # link <ns> <interface> <ipv4> <ipv6>
  ip link add "$2" netns "$1" type veth peer name "p-${1#hl-}" netns hl-switch
  ip -n hl-switch link set "p-${1#hl-}" master br0 up
  ip -n "$1" addr add "$3" dev "$2"
  if [ $V6 = yes ]; then ip -n "$1" -6 addr add "$4" dev "$2" nodad; fi
  ip -n "$1" link set "$2" up
}

up() {
  ip netns list | grep -q '^hl-server' && { echo "Lab আগে থেকেই চালু। নতুন করে চাইলে: down, তারপর up"; exit 0; }
  trap 'echo "Lab বানাতে সমস্যা, পরিষ্কার করছি।"; down' ERR
  for n in $NS; do ip netns add "$n"; ip -n "$n" link set lo up; done
  ip -n hl-switch link add br0 type bridge
  ip -n hl-switch link set br0 up
  link hl-hacker eth0 198.51.100.66/24 2001:db8:1::66/64
  link hl-office eth0 198.51.100.10/24 2001:db8:1::10/64
  link hl-server wan0 198.51.100.20/24 2001:db8:1::20/64
  ip link add lan0 netns hl-server type veth peer name eth0 netns hl-db
  ip -n hl-server addr add 10.0.0.1/24 dev lan0
  ip -n hl-server link set lan0 up
  ip -n hl-db addr add 10.0.0.50/24 dev eth0
  ip -n hl-db link set eth0 up
  ip -n hl-db route add default via 10.0.0.1
  mkdir -p "$RUN"
  ip netns exec hl-server python3 "$HERE/fake_services.py" 22 80 443 3306 8080 >/dev/null 2>&1 & echo $! >"$RUN/pids"
  ip netns exec hl-db     python3 "$HERE/fake_services.py" 80 5432 >/dev/null 2>&1 & echo $! >>"$RUN/pids"
  sleep 1
  echo "Lab চালু। Server-এর ভেতরে ঢুকতে: sudo ip netns exec hl-server bash"
}

down() {
  if [ -f "$RUN/pids" ]; then
    while read -r p; do kill "$p" 2>/dev/null || true; done <"$RUN/pids"
    rm -f "$RUN/pids"
  fi
  for n in $NS; do ip netns del "$n" 2>/dev/null || true; done
  echo "Lab বন্ধ, সব পরিষ্কার।"
}

reset() {  # শুধু server-এর firewall খালি করে
  ip netns exec hl-server nft flush ruleset
  if command -v ipset >/dev/null; then ip netns exec hl-server ipset destroy 2>/dev/null || true; fi
  echo "hl-server-এর firewall খালি (সব খোলা)।"
}

probe() {  # probe <ns> <ip> <port>
  local out
  if out=$(ip netns exec "$1" timeout 2 bash -c "exec 3<>/dev/tcp/$2/$3" 2>&1); then echo open
  elif grep -q refused <<<"$out"; then echo refused
  elif grep -Eqi 'no route|prohibited|unreachable' <<<"$out"; then echo rejected
  else echo timeout; fi
}

test_all() {  # সব দরজায় একসাথে টোকা, তাই ২-৩ সেকেন্ডেই শেষ
  local ips="198.51.100.20" tmp who ip p
  [ $V6 = yes ] && ips="$ips 2001:db8:1::20"
  tmp=$(mktemp -d)
  for who in hacker office; do
    for ip in $ips; do
      for p in 22 80 443 3306 8080; do probe "hl-$who" "$ip" "$p" >"$tmp/$who-$ip-$p" & done
    done
    { ip netns exec "hl-$who" ping -c1 -W1 198.51.100.20 >/dev/null 2>&1 && echo yes || echo no; } >"$tmp/ping-$who" &
  done
  wait
  printf '%-8s %-17s %-9s %-9s %-9s %-9s %-9s %s\n' from to 22 80 443 3306 8080 ping
  for who in hacker office; do
    for ip in $ips; do
      printf '%-8s %-17s' "$who" "$ip"
      for p in 22 80 443 3306 8080; do printf ' %-9s' "$(cat "$tmp/$who-$ip-$p")"; done
      [ "$ip" = 198.51.100.20 ] && printf ' %s' "$(cat "$tmp/ping-$who")"
      echo
    done
  done
  rm -r "$tmp"
}

case "${1:-}" in
  up) up ;; down) down ;; reset) reset ;; test) test_all ;;
  status) ip netns list; ip netns exec hl-server ss -tlnp ;;
  *) grep '^# ব্যবহার' "$0"; exit 1 ;;
esac
