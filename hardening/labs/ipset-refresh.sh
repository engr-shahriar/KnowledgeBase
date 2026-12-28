#!/usr/bin/env bash
# একটা blocklist file থেকে ipset তালিকা এক মুহূর্তে (atomic) বদলায়। ব্যাখ্যা: Module 14।
# ব্যবহার: sudo bash ipset-refresh.sh SET_NAME FILE
#   FILE: প্রতি লাইনে একটা IPv4 বা CIDR; '#' বা ';'-এর পরের অংশ মন্তব্য
set -euo pipefail
[ $# -eq 2 ] || { echo "ব্যবহার: $0 SET_NAME FILE" >&2; exit 2; }
set_name=$1 file=$2 tmp="$1-new"
MIN=${MIN:-1}                       # এর কম ঠিকানা পেলে তালিকা বদলাবে না

work=$(mktemp)
trap 'rm -f "$work"; ipset destroy "$tmp" 2>/dev/null || true' EXIT

# শুধু IPv4/CIDR-এর মতো দেখতে লাইন, আর নিজের/private ঠিকানা বাদ
sed -E 's/[#;].*//; s/[[:space:]]//g' "$file" \
  | { grep -E '^([0-9]{1,3}\.){3}[0-9]{1,3}(/([1-9]|[12][0-9]|3[0-2]))?$' || true; } \
  | { grep -vE '^(0|10|127)\.|^192\.168\.|^172\.(1[6-9]|2[0-9]|3[01])\.|^169\.254\.' || true; } \
  | sort -u > "$work"
count=$(wc -l < "$work")
[ "$count" -ge "$MIN" ] || { echo "মাত্র $count টা ঠিকানা, তাই পুরনো তালিকাই রইল" >&2; exit 1; }

max=$(( count * 2 > 65536 ? count * 2 : 65536 ))
ipset create -exist "$set_name" hash:net family inet maxelem "$max"
ipset destroy "$tmp" 2>/dev/null || true
{
  echo "create $tmp hash:net family inet maxelem $max"
  sed "s/^/add $tmp /" "$work"
} | ipset restore -exist            # নতুন তালিকা পাশে তৈরি, firewall এখনও পুরনোটা দেখছে
ipset swap "$tmp" "$set_name"       # চোখের পলকে অদলবদল
echo "$set_name: $count টা ঠিকানা চালু"
