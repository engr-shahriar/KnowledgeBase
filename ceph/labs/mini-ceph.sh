#!/bin/bash
# mini-ceph: নিজের laptop-এ আসল Ceph cluster, আলাদা disk ছাড়াই (শুধু শেখার জন্য)
#   ./mini-ceph.sh up      ৪ node, ৩ mon, ২ mgr, ৮ OSD, ৩ MDS, ১ RGW
#   ./mini-ceph.sh sh [node1]   node-এর ভেতরে ঢোকা
#   ./mini-ceph.sh fresh   মুছে নতুন করে     ./mini-ceph.sh down   সব মোছা
set -euo pipefail
cd "$(dirname "$0")"
IMG=mini-ceph:tentacle NET=mini-ceph NODES=(node1 node2 node3 node4) SUB=172.30.77
IP() { echo "$SUB.1${1#node}"; }
on() { local n=$1; shift; docker exec "$n" "$@"; }
down() {
  docker rm -f "${NODES[@]}" >/dev/null 2>&1 || true
  docker volume rm mini-ceph-etc "${NODES[@]/#/mini-ceph-}" >/dev/null 2>&1 || true
  docker network rm "$NET" >/dev/null 2>&1 || true
}
run() {
  docker run -d --init --name "$1" --hostname "$1" --network "$NET" --ip "$(IP "$1")" \
    --cap-add SYS_ADMIN --device /dev/fuse --security-opt apparmor=unconfined \
    -v mini-ceph-etc:/etc/ceph -v "mini-ceph-$1:/var/lib/ceph" ${2:+-p 127.0.0.1:8080:8080 -p 127.0.0.1:8000:8000} "$IMG" >/dev/null
}
up() {
  docker inspect node1 >/dev/null 2>&1 && { echo "node1 আছে। নতুন করে চাইলে: $0 fresh"; exit 1; }
  docker build -q -t "$IMG" . >/dev/null
  docker network create --subnet "$SUB.0/24" "$NET" >/dev/null
  echo "[1/5] node চালু"; run node1 ports; for n in node2 node3 node4; do run "$n"; done; sleep 2
  echo "[2/5] প্রথম mon ও mgr"
  on node1 bash -ec '
    fsid=$(uuidgen); ip=$(hostname -i)
    cat > /etc/ceph/ceph.conf <<C
[global]
fsid = $fsid
mon_host = '"$SUB.11,$SUB.12,$SUB.13"'
public_network = '"$SUB.0/24"'
auth_client_required = cephx
auth_cluster_required = cephx
auth_service_required = cephx
C
    ceph-authtool -C /tmp/mon.k --gen-key -n mon. --cap mon "allow *" >/dev/null
    ceph-authtool -C /etc/ceph/ceph.client.admin.keyring --gen-key -n client.admin --cap mon "allow *" --cap osd "allow *" --cap mds "allow *" --cap mgr "allow *" >/dev/null
    ceph-authtool /tmp/mon.k --import-keyring /etc/ceph/ceph.client.admin.keyring >/dev/null
    monmaptool --create --fsid "$fsid" --addv node1 "[v2:$ip:3300,v1:$ip:6789]" /tmp/monmap >/dev/null
    d=/var/lib/ceph/mon/ceph-node1; mkdir -p $d; chown ceph /tmp/mon.k /tmp/monmap $d
    ceph-mon --mkfs -i node1 --monmap /tmp/monmap --keyring /tmp/mon.k --setuser ceph --setgroup ceph
    touch $d/done; chown -R ceph:ceph $d; rm /tmp/mon.k /tmp/monmap; svc start mon.node1
    ceph config set global osd_memory_target 939524096
    ceph config set mon auth_allow_insecure_global_id_reclaim false
    ceph config set osd bluestore_block_size 10737418240
    ceph config set mon mon_data_avail_warn 5
    ceph config set global mon_max_pg_per_osd 500
    svc add-mgr'
  echo "[3/5] বাকি mon, mgr"; on node2 svc add-mon; on node3 svc add-mon; on node2 svc add-mgr
  echo "[4/5] ৮টা OSD (প্রতিটি 10G, আসলে যতটুকু লেখা হয় ততটুকু জায়গা নেয়)"
  for _ in 1 2; do for n in "${NODES[@]}"; do on "$n" svc add-osd 10G & sleep 1; done; wait; done
  echo "[5/5] CephFS ও RGW"
  for n in node1 node2 node3; do on "$n" svc add-mds & done; wait
  on node1 ceph fs volume create labfs >/dev/null 2>&1 || on node1 bash -c 'ceph osd pool create cephfs.labfs.meta; ceph osd pool create cephfs.labfs.data; ceph fs new labfs cephfs.labfs.meta cephfs.labfs.data'
  on node1 svc add-rgw
  echo "HEALTH_OK-এর অপেক্ষা..."; for _ in $(seq 60); do on node1 ceph health | grep -q HEALTH_OK && break; sleep 3; done
  on node1 ceph -s; echo "ঢুকুন: $0 sh node1"
}
case "${1:-}" in
  up) up ;; down) down; echo "সব মোছা হয়েছে" ;; fresh) down; up ;;
  sh) docker exec -it "${2:-node1}" bash ;;
  *) sed -n 2,6p "$0" ;;
esac
