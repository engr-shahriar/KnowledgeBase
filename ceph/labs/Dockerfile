# শেখার জন্য ছোট Ceph node (Ubuntu 26.04-এর নিজস্ব Ceph Tentacle package)। Production-এর জন্য নয়।
FROM ubuntu:26.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ceph-mon ceph-mgr ceph-osd ceph-mds ceph-common ceph-fuse radosgw rbd-mirror ceph-volume \
      ceph-mgr-modules-core ceph-mgr-dashboard ceph-mgr-cephadm ceph-mgr-diskprediction-local python3-boto3 \
      s3cmd fio jq attr less vim-tiny iproute2 iputils-ping procps curl openssl xxd file \
 && rm -rf /var/lib/apt/lists/*
COPY fix-mgr.sh /usr/local/bin/fix-mgr.sh
RUN bash /usr/local/bin/fix-mgr.sh
COPY node.sh /usr/local/bin/node.sh
RUN chmod +x /usr/local/bin/node.sh && ln -s node.sh /usr/local/bin/svc
CMD ["/usr/local/bin/node.sh","boot"]
