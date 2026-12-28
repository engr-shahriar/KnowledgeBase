#!/usr/bin/env bash
# lab.sh: এক Linux machine-এর ভেতরেই ফোন, দুটো router আর PBX (network namespace)।
# আসল network-এ হাত পড়ে না। Reboot করলে সব মুছে যায়।
#
#   phone 192.168.10.51 ── r1 ──(10.0.12.0/30)── r2 ── pbx 203.0.113.10
#                  .1 ┘      .1             .2      └ .1   (SIP 5060, HTTP 8080)
#
# ব্যবহার: sudo bash lab.sh up | down | on <phone|r1|r2|pbx> <command...>
#          sudo bash lab.sh call [voip.py-এর option]
#          sudo bash lab.sh fault <loss|oneway|reject|drop|mtu|frag|dscp|pbxdown> | clear
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "sudo দিয়ে চালান"; exit 1; }
HERE=$(cd "$(dirname "$0")" && pwd)
RUN=/run/nettools-lab
on() { local n=$1; shift; ip netns exec "nt-$n" "$@"; }

wire() {  # wire <ns1> <if1> <ip1> <ns2> <if2> <ip2>
  ip link add "$2" netns "nt-$1" type veth peer name "$5" netns "nt-$4"
  ip -n "nt-$1" addr add "$3" dev "$2"; ip -n "nt-$1" link set "$2" up
  ip -n "nt-$4" addr add "$6" dev "$5"; ip -n "nt-$4" link set "$5" up
}

start_pbx() {
  on pbx python3 "$HERE/voip.py" pbx 203.0.113.10 >"$RUN/pbx.log" 2>&1 & echo $! >"$RUN/pbx.pid"
  sleep 0.5
}
stop() {  # stop <pbx|www>: pid file খালি হলে মানে বন্ধ
  if [ -s "$RUN/$1.pid" ]; then kill "$(cat "$RUN/$1.pid")" 2>/dev/null || true; : >"$RUN/$1.pid"; fi
}

up() {
  if ip netns list | grep -q '^nt-phone'; then echo "Lab আগে থেকেই চালু"; return; fi
  trap 'echo "Lab বানাতে সমস্যা, পরিষ্কার করছি"; down' ERR
  mkdir -p "$RUN/www"
  for n in phone r1 r2 pbx; do ip netns add "nt-$n"; ip -n "nt-$n" link set lo up; done
  wire phone eth0 192.168.10.51/24 r1 lan 192.168.10.1/24
  wire r1 wan 10.0.12.1/30 r2 wan 10.0.12.2/30
  wire r2 lan 203.0.113.1/24 pbx eth0 203.0.113.10/24
  for r in r1 r2; do on $r sysctl -qw net.ipv4.ip_forward=1; done
  for n in r1 r2 pbx; do on $n sysctl -qw net.ipv4.icmp_ratelimit=0; done     # আসল router সীমা রাখে; lab-এ পরিষ্কার ফল চাই
  ip -n nt-phone route add default via 192.168.10.1
  ip -n nt-r1 route add default via 10.0.12.2
  ip -n nt-r2 route add 192.168.10.0/24 via 10.0.12.1
  ip -n nt-pbx route add default via 203.0.113.1
  head -c 300000 /dev/zero >"$RUN/www/big.bin"; echo "hello from pbx" >"$RUN/www/index.html"
  on pbx python3 -m http.server 8080 -d "$RUN/www" >/dev/null 2>&1 & echo $! >"$RUN/www.pid"
  start_pbx
  trap - ERR
  echo "Lab চালু। ফোনের ভেতরে ঢুকতে: sudo ip netns exec nt-phone bash"
}

down() {
  stop pbx; stop www
  for n in phone r1 r2 pbx; do ip netns del "nt-$n" 2>/dev/null || true; done
  echo "Lab বন্ধ।"
}

clear_faults() {
  on r1 tc qdisc del dev wan root 2>/dev/null || true
  on r1 nft flush ruleset; on r2 nft flush ruleset
  on r1 ip link set wan mtu 1500; on r2 ip link set wan mtu 1500
  on phone ip route flush cache; on pbx ip route flush cache
  [ -s "$RUN/pbx.pid" ] || start_pbx
}

block() {  # block <router> <nft rule>
  on "$1" nft add table ip lab
  on "$1" nft add chain ip lab lab_fwd '{ type filter hook forward priority 0; }'
  on "$1" nft add rule ip lab lab_fwd "$2"
}

fault() {
  clear_faults
  case "${1:-}" in
    loss)    on r1 tc qdisc add dev wan root netem loss 5% delay 40ms 15ms ;;           # ফোন → PBX খারাপ
    oneway)  block r2 'ip saddr 192.168.10.51 udp dport 10000-20000 drop' ;;            # ফোনের কণ্ঠ আটকাও
    reject)  block r2 'udp dport 5060 reject with icmp type admin-prohibited' ;;        # firewall "না" বলে
    drop)    block r2 'udp dport 5060 drop' ;;                                          # firewall চুপ
    mtu)     on r1 ip link set wan mtu 1400; on r2 ip link set wan mtu 1400             # সরু পথ, আর
             on r2 nft add table ip lab                                                 # "ছোট করো" ICMP গায়েব
             on r2 nft add chain ip lab lab_out '{ type filter hook output priority 0; }'
             on r2 nft add rule ip lab lab_out 'icmp type destination-unreachable drop' ;;
    frag)    block r2 'ip frag-off & 0x1fff != 0 drop' ;;                               # ২য় টুকরো ফেলো
    dscp)    block r1 'ip dscp set cs0' ;;                                              # QoS চিহ্ন মোছো
    pbxdown) stop pbx ;;
    *) grep 'fault <' "$0" | head -1; exit 1 ;;
  esac
  echo "সমস্যা চালু: $1   (ঠিক করতে: lab.sh clear)"
}

case "${1:-}" in
  up) up ;; down) down ;;
  on) shift; on "$@" ;;
  call) shift; on phone python3 "$HERE/voip.py" call 192.168.10.51 203.0.113.10 "$@" ;;
  fault) fault "${2:-}" ;;
  clear) clear_faults; echo "সব ঠিক করা হলো" ;;
  *) sed -n '/^# ব্যবহার/,/^set/p' "$0" | grep '^#'; exit 1 ;;
esac
