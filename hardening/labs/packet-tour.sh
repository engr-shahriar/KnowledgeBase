#!/usr/bin/env bash
# একটা packet কোন কোন table ও chain পার হয়, নিজের চোখে দেখুন। ব্যাখ্যা: Module 11।
# শুধু netlab-এর hl-server-এর ভেতরে নিয়ম বসায়; আসল machine-এর firewall ছোঁয় না।
# ব্যবহার: sudo bash netlab.sh up && sudo bash packet-tour.sh
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "sudo দিয়ে চালান"; exit 1; }
ip netns list | grep -qw hl-server || { echo "আগে চালান: sudo bash netlab.sh up"; exit 1; }

S=(ip netns exec hl-server)
O=(ip netns exec hl-office)
ID="T$$"
old=$(sysctl -n net.netfilter.nf_log_all_netns)
tables=(raw mangle nat filter security)

clean() {
  for t in "${tables[@]}"; do "${S[@]}" iptables -t "$t" -F; done
}
trap 'clean; sysctl -qw net.netfilter.nf_log_all_netns="$old"' EXIT

clean
sysctl -qw net.netfilter.nf_log_all_netns=1          # namespace-এর LOG দেখার অনুমতি
"${S[@]}" sysctl -qw net.ipv4.ip_forward=1

# প্রতিটা table-এর প্রতিটা built-in chain-এ একটা করে LOG নিয়ম
for t in "${tables[@]}"; do
  for c in $("${S[@]}" iptables -t "$t" -S | awk '$1=="-P"{print $2}'); do
    "${S[@]}" iptables -t "$t" -A "$c" -p tcp --syn -j LOG --log-prefix "$ID $t/$c "
  done
done
"${S[@]}" iptables -t nat -A PREROUTING -i wan0 -p tcp --dport 9000 -j DNAT --to-destination 10.0.0.50:80

seen=0
show() {  # নতুন লাইনগুলো সাজিয়ে দেখায়
  local all n=0
  sleep 0.3
  all=$(dmesg | grep -F "$ID " || true)
  printf '\n== %s\n' "$1"
  while read -r line; do
    n=$((n + 1)); [ "$n" -le "$seen" ] && continue
    printf '  %-20s গন্তব্য %s:%s\n' \
      "$(sed -E "s/.*$ID ([a-z]+\/[A-Z]+).*/\1/" <<<"$line")" \
      "$(sed -E 's/.* DST=([0-9.]+).*/\1/' <<<"$line")" \
      "$(sed -E 's/.* DPT=([0-9]+).*/\1/' <<<"$line")"
  done <<<"$all"
  seen=$n
}

"${O[@]}" curl -s -m 2 -o /dev/null http://198.51.100.20/ || true
show "১. অতিথি এল server-এর নিজের website-এ (INPUT পথ)"
"${O[@]}" curl -s -m 2 -o /dev/null http://198.51.100.20:9000/ || true
show "২. অতিথিকে পাঠানো হলো পেছনের db-তে (FORWARD পথ, DNAT সহ)"
"${S[@]}" timeout 1 bash -c 'exec 3<>/dev/tcp/198.51.100.10/7777' 2>/dev/null || true
show "৩. server নিজে বাইরে গেল (OUTPUT পথ)"
