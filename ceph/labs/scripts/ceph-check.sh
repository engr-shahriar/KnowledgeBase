#!/bin/bash
# ceph-check.sh: সকালের স্বাস্থ্য পরীক্ষা। শুধু পড়ে, কিছু বদলায় না।
# Exit: 0 ঠিক, 1 সতর্ক, 2 বিপদ (cron/Nagios-এ চলবে)।  লাগে: ceph, jq
set -uo pipefail
WARN_USED=${WARN_USED:-70} WARN_OSD=${WARN_OSD:-80} WARN_LAT=${WARN_LAT:-100}
rc=0
ok()   { echo "✅ $*"; }
warn() { echo "⚠️  $*"; if [ $rc -lt 1 ]; then rc=1; fi; }
bad()  { echo "🔥 $*"; rc=2; }
q()    { timeout 20 ceph "$@" --format json 2>/dev/null; }

s=$(q -s) || { bad "ceph উত্তর দিচ্ছে না: quorum, network বা keyring দেখুন (Module 37)"; exit 2; }

h=$(jq -r .health.status <<<"$s")
case $h in HEALTH_OK) ok "Health OK";; HEALTH_WARN) warn "$h";; *) bad "$h";; esac
jq -r '.health.checks // {} | to_entries[] | "     \(.key): \(.value.summary.message)"' <<<"$s"
m=$(jq -r '.health.mutes // [] | map(.code) | join(" ")' <<<"$s"); [ -n "$m" ] && warn "চুপ করানো সতর্কতা আছে: $m"

read -r mons quorum <<<"$(jq -r '"\(.monmap.num_mons) \(.quorum | length)"' <<<"$s")"
if [ "$mons" = "$quorum" ]; then ok "MON $quorum/$mons"; else bad "MON $quorum/$mons"; fi
[ "$mons" -lt 3 ] && warn "MON মাত্র $mons টা, অন্তত ৩টা চাই"

read -r osds up in <<<"$(jq -r '"\(.osdmap.num_osds) \(.osdmap.num_up_osds) \(.osdmap.num_in_osds)"' <<<"$s")"
if [ "$osds" = "$up" ] && [ "$osds" = "$in" ]; then ok "OSD $osds টা, সব up ও in"; else bad "OSD মোট $osds, up $up, in $in"; fi

notclean=$(jq '[.pgmap.pgs_by_state[]? | select(.state_name | test("^active\\+clean(\\+scrubbing(\\+deep)?)?$") | not) | .count] | add // 0' <<<"$s")
if [ "$notclean" = 0 ]; then ok "সব PG active+clean"; else warn "$notclean টা PG clean নয়"; fi

df=$(q osd df)
used=$(jq '.summary.average_utilization | floor' <<<"$df")
read -r top topp <<<"$(jq -r '.nodes | max_by(.utilization) | "\(.name) \(.utilization | floor)"' <<<"$df")"
if [ "$used" -ge "$WARN_USED" ]; then warn "Cluster $used% ভরা"; else ok "Cluster $used% ভরা"; fi
if [ "$topp" -ge "$WARN_OSD" ]; then bad "সবচেয়ে ভরা $top: $topp%"; else ok "সবচেয়ে ভরা $top: $topp%"; fi

slow=$(q osd perf | jq -r --argjson l "$WARN_LAT" '(.osdstats // .).osd_perf_infos[] | select(.perf_stats.commit_latency_ms > $l) | "osd.\(.id)=\(.perf_stats.commit_latency_ms)ms"' | xargs)
if [ -n "$slow" ]; then warn "ধীর OSD: $slow"; else ok "কোনো OSD ${WARN_LAT}ms-এর বেশি ধীর নয়"; fi

pools=$(q osd pool ls detail)
risky=$(jq -r '.[] | select(.type == 1 and (.size < 3 or .min_size < 2)) | "\(.pool_name)(size=\(.size),min=\(.min_size))"' <<<"$pools" | xargs)
[ -n "$risky" ] && warn "ঝুঁকিপূর্ণ pool: $risky"
[ "$(timeout 20 ceph config get mon mon_allow_pool_delete 2>/dev/null)" = true ] && warn "mon_allow_pool_delete চালু আছে, বন্ধ করুন"

crash=$(timeout 20 ceph crash ls-new --format json 2>/dev/null | jq length 2>/dev/null || echo 0)
[ "${crash:-0}" -gt 0 ] && warn "$crash টা নতুন crash: ceph crash ls-new"
nv=$(q versions | jq '.overall | length')
if [ "$nv" = 1 ]; then ok "সবাই এক version-এ"; else warn "$nv রকম version চলছে"; fi
exit $rc
