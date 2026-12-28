#!/bin/bash
# প্রতিটি lab node-এর ভেতরে চলে। cephadm/systemd-এর জায়গায় ছোট একটা বিকল্প।
#   svc ls | svc start osd.3 | svc stop osd.3 | svc kill osd.3 | svc restart osd.3
H=$(hostname -s); L=/var/lib/ceph

pid() { pgrep -f -- "^/?[a-z/-]*(ceph-(mon|mgr|osd|mds)|radosgw|rbd-mirror) .*--name $1( |\$)" | head -1; }
bin() { case $1 in client.rgw*) echo radosgw;; client.rbd-mirror*) echo rbd-mirror;; *) echo "ceph-${1%%.*}";; esac; }
start() {
  [ -n "$(pid "$1")" ] && { echo "$1 আগে থেকেই চলছে"; return; }
  rm -f "/etc/ceph/stopped.$H.$1"
  "$(bin "$1")" --cluster ceph --name "$1" --setuser ceph --setgroup ceph >"/var/log/ceph/start-$1.log" 2>&1 && echo "$1 started" || { echo "$1 চালু হয়নি:"; tail -5 "/var/log/ceph/start-$1.log"; return 1; }
}
stop() {  # $2 = TERM বা KILL
  local p; p=$(pid "$1"); [ -z "$p" ] && { echo "$1 চলছে না"; return; }
  touch "/etc/ceph/stopped.$H.$1"; kill -"${2:-TERM}" "$p"
  for _ in $(seq 60); do kill -0 "$p" 2>/dev/null || { echo "$1 stopped"; return; }; sleep 0.5; done
  echo "$1 এখনো থামেনি (pid $p)"; return 1
}
daemons() {
  local d
  for d in "$L"/mon/ceph-*; do [ -f "$d/done" ] && echo "mon.${d##*/ceph-}"; done
  for d in "$L"/mgr/ceph-*; do [ -f "$d/keyring" ] && echo "mgr.${d##*/ceph-}"; done
  for d in "$L"/osd/ceph-*; do [ -f "$d/ready" ] && echo "osd.${d##*/ceph-}"; done
  for d in "$L"/mds/ceph-*; do [ -f "$d/keyring" ] && echo "mds.${d##*/ceph-}"; done
  for d in "$L"/radosgw/ceph-*; do [ -f "$d/keyring" ] && echo "client.${d##*/ceph-}"; done
}
case "${1:-ls}" in
  boot)
    install -d -o ceph -g ceph /var/run/ceph /var/log/ceph "$L"/{mon,mgr,osd,mds,radosgw,tmp,crash,crash/posted,bootstrap-osd}
    ulimit -n 65536 2>/dev/null || true
    for d in $(daemons); do [ -e "/etc/ceph/stopped.$H.$d" ] || start "$d"; done
    trap 'for d in $(daemons | tac); do p=$(pid "$d"); [ -n "$p" ] && kill "$p"; done; sleep 3; exit 0' TERM INT
    while :; do sleep 1 & wait $!; done ;;
  ls) for d in $(daemons); do p=$(pid "$d"); printf '%-24s %s\n' "$d" "${p:+running (pid $p)}${p:-stopped}" | sed -E 's/\)[0-9]+$/)/'; done ;;
  start|stop) "$1" "$2" ;;
  kill) stop "$2" KILL ;;
  restart) stop "$2"; start "$2" ;;
  add-osd)  # svc add-osd [size]   নতুন file-ভিত্তিক "disk" দিয়ে OSD
    fsid=$(uuidgen); key=$(ceph-authtool --gen-print-key)
    id=$(printf '{"cephx_secret":"%s"%s}' "$key" "${3:+,\"crush_device_class\":\"$3\"}" | ceph osd new "$fsid" -i -) || exit 1
    d=$L/osd/ceph-$id; mkdir -p "$d"; truncate -s "${2:-10G}" "$d/block"
    printf '[osd.%s]\n\tkey = %s\n' "$id" "$key" > "$d/keyring"
    ceph mon getmap -o "$d/activate.monmap" 2>/dev/null; echo bluestore > "$d/type"
    chown -R ceph:ceph "$d"
    ceph-osd --cluster ceph -i "$id" --mkfs --osd-uuid "$fsid" --monmap "$d/activate.monmap" --osd-data "$d" --setuser ceph --setgroup ceph >/var/log/ceph/mkfs-$id.log 2>&1 || { tail -5 /var/log/ceph/mkfs-$id.log; exit 1; }
    touch "$d/ready"; start "osd.$id" ;;
  add-mon)
    d=$L/mon/ceph-$H; mkdir -p "$d"; ceph auth get mon. -o /tmp/mk 2>/dev/null; ceph mon getmap -o /tmp/mm 2>/dev/null
    chown ceph /tmp/mk /tmp/mm "$d"; ceph-mon --mkfs -i "$H" --monmap /tmp/mm --keyring /tmp/mk --setuser ceph --setgroup ceph
    touch "$d/done"; chown -R ceph:ceph "$d"; rm -f /tmp/mk /tmp/mm; start "mon.$H" ;;
  add-mgr)
    d=$L/mgr/ceph-$H; mkdir -p "$d"
    ceph auth get-or-create "mgr.$H" mon 'allow profile mgr' osd 'allow *' mds 'allow *' > "$d/keyring"
    chown -R ceph:ceph "$d"; start "mgr.$H" ;;
  add-mds)
    d=$L/mds/ceph-$H; mkdir -p "$d"
    ceph auth get-or-create "mds.$H" mon 'profile mds' mgr 'profile mds' mds 'allow *' osd 'allow *' > "$d/keyring"
    chown -R ceph:ceph "$d"; start "mds.$H" ;;
  add-rgw)
    n=client.rgw.$H; d=$L/radosgw/ceph-rgw.$H; mkdir -p "$d"
    ceph auth get-or-create "$n" mon 'allow rw' mgr 'allow rw' osd 'allow rwx' > "$d/keyring"
    ceph config set "$n" rgw_frontends 'beast port=8000'
    chown -R ceph:ceph "$d"; start "$n" ;;
  *) sed -n 2,3p "$0"; exit 1 ;;
esac
