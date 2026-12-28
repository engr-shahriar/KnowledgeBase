# Module 24: Kubernetes: Rook ও ceph-csi

[⬅ পূর্ববর্তী: Proxmox, KVM/libvirt ও OpenStack-এর সাথে Ceph](23-proxmox-kvm-openstack.md) | [Course home](README.md) | [পরবর্তী: Monitoring ➡](25-monitoring-and-alerting.md)

**Level:** Advanced · **সময়:** ৩–৪ ঘণ্টা · **Hands-on:** K8s cluster (official example থেকে; আমাদের lab-এ চালানো হয়নি)

---

## 24.1 দুই পথ ⭐

| | **ceph-csi একা** | **Rook** |
|---|---|---|
| Ceph কোথায় | বাইরে (আমাদের cephadm cluster) | Kubernetes-এর **ভেতরে** |
| কে সামলায় | আপনি | Rook operator |
| কবে | Ceph আগেই আছে, অনেকে ব্যবহার করে | শুধু K8s, আলাদা storage team নেই |

**CSI** = Kubernetes আর storage-এর মাঝের চুক্তি। App বলে "১০ GB চাই" (PVC), CSI গিয়ে RBD image বানিয়ে লাগিয়ে দেয়।

| PVC mode | মানে | পেছনে |
|---|---|---|
| `ReadWriteOnce` | এক node | RBD ⭐ |
| `ReadWriteMany` | অনেক pod | CephFS ⭐ |

---

## 24.2 Rook: Kubernetes-এর ভেতরে Ceph

### শর্ত

- ৩+ worker node, প্রতিটায় **খালি disk** (partition নেই)
- Node-এ `lvm2` (encryption বা LVM-এ), kernel-এ `rbd` module
- Default-এ msgr2, তাই kernel **5.11+**

### বসানো

```bash
git clone --single-branch --branch v1.21.5 https://github.com/rook/rook.git
cd rook/deploy/examples
kubectl create -f crds.yaml -f common.yaml -f csi-operator.yaml
kubectl create -f operator.yaml
kubectl -n rook-ceph get pod                  # operator Running?
```

`cluster.yaml`-এ যা দেখবেন:

```yaml
spec:
  cephVersion:
    image: quay.io/ceph/ceph:v20.2.6
  dataDirHostPath: /var/lib/rook        # MON-এর data, node-এ থাকে ⚠️
  security:
    cephx:
      csi:
        keyType: aes                    # node kernel 7.0-র নিচে হলে এটাই
  mon:
    count: 3
    allowMultiplePerNode: false
  storage:
    useAllNodes: true
    useAllDevices: false                # ⭐ true মানে সব খালি disk নেবে
    deviceFilter: "^nvme[1-9]n1$"
```

```bash
kubectl create -f cluster.yaml
kubectl -n rook-ceph get cephcluster -w       # HEALTH_OK, ৫–১০ মিনিট
kubectl create -f toolbox.yaml
kubectl -n rook-ceph exec -it deploy/rook-ceph-tools -- ceph -s
```

⭐ **toolbox** = `cephadm shell`-এর মতো। এই course-এর `ceph` command সব এখানে।

⚠️ Rook-এ `ceph osd pool create`, `ceph config set` হাতে করলে operator আবার আগের মতো করে দিতে পারে। YAML (CR) বদলান।

---

## 24.3 StorageClass ও PVC ⭐⭐

```bash
kubectl create -f csi/rbd/storageclass.yaml          # rook-ceph-block
kubectl create -f filesystem.yaml
kubectl create -f csi/cephfs/storageclass.yaml       # rook-cephfs
```

App:

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: db-data
spec:
  accessModes: [ReadWriteOnce]
  storageClassName: rook-ceph-block
  resources:
    requests:
      storage: 10Gi
---
apiVersion: v1
kind: Pod
metadata:
  name: demo
spec:
  containers:
    - name: app
      image: nginx
      volumeMounts:
        - {name: data, mountPath: /usr/share/nginx/html}
  volumes:
    - name: data
      persistentVolumeClaim: {claimName: db-data}
```

```bash
kubectl get pvc db-data                 # Bound ✅
kubectl patch pvc db-data -p '{"spec":{"resources":{"requests":{"storage":"20Gi"}}}}'     # চলন্ত অবস্থায় বড়
```

⚠️ Example StorageClass-এ `reclaimPolicy: Delete`: PVC মুছলে data-ও যায়। Database-এর জন্য `Retain`-ওয়ালা আলাদা class বানান।

---

## 24.4 বাইরের Ceph + ceph-csi

Ceph-এ:

```bash
ceph osd pool create kubernetes && rbd pool init kubernetes
ceph auth get-or-create client.kubernetes mon 'profile rbd' osd 'profile rbd pool=kubernetes' mgr 'profile rbd pool=kubernetes'
ceph fsid
```

Kubernetes-এ:

```bash
helm repo add ceph-csi https://ceph.github.io/csi-charts
cat > values.yaml <<EOF
csiConfig:
  - clusterID: "YOUR-FSID"
    monitors: ["192.168.50.11:6789", "192.168.50.12:6789", "192.168.50.13:6789"]
storageClass:
  create: true
  name: ceph-rbd
  clusterID: "YOUR-FSID"
  pool: kubernetes
secret:
  create: true
  userID: kubernetes
  userKey: "KEY-HERE"
EOF
helm install ceph-csi-rbd ceph-csi/ceph-csi-rbd -n ceph-csi --create-namespace -f values.yaml
```

Rook দিয়েও বাইরের Ceph জোড়া যায় ("external cluster" mode), দুইয়ের মাঝামাঝি পথ।

---

## 24.5 Rook-এ OSD বদল

```bash
kubectl -n rook-ceph scale deploy rook-ceph-operator --replicas=0      # operator থামাও
kubectl -n rook-ceph scale deploy rook-ceph-osd-3 --replicas=0
kubectl -n rook-ceph exec deploy/rook-ceph-tools -- ceph osd out 3
# ceph -s-এ সব active+clean হওয়া পর্যন্ত অপেক্ষা
kubectl -n rook-ceph exec deploy/rook-ceph-tools -- ceph osd safe-to-destroy 3
kubectl rook-ceph rook purge-osd 3                                       # krew plugin
kubectl -n rook-ceph delete deploy rook-ceph-osd-3
# disk বদলে:
kubectl -n rook-ceph scale deploy rook-ceph-operator --replicas=1
```

---

## 24.6 সমস্যা ও ওষুধ ⭐⭐

| লক্ষণ | দেখুন |
|---|---|
| PVC `Pending` | `kubectl describe pvc` নিচের Events; Ceph HEALTH; provisioner pod-এর log |
| Pod `ContainerCreating`, mount ঝুলে | node-এ `lsmod \| grep rbd`, node → MON/OSD network |
| `Multi-Attach error` | RWO volume আগের node-এ এখনো লাগা। Node মরা হলে `node.kubernetes.io/out-of-service` taint |
| OSD pod হয় না | `kubectl -n rook-ceph logs -l app=rook-ceph-osd-prepare`; disk খালি নয় |
| আবার install-এ MON উঠে না | node-এ পুরনো `/var/lib/rook` রয়ে গেছে |
| `rbd image ... is still being used` | অন্য কোথাও mount; `rbd status` |

```bash
kubectl -n rook-ceph logs deploy/rook-ceph-operator --tail=100
kubectl -n rook-ceph describe cephcluster rook-ceph | tail -30
```

---

## 24.7 পুরো মুছে নতুন করে (lab-এ) ⚠️

ক্রম ভুল করলে namespace `Terminating`-এ আটকে যায়:

1. সব PVC ও app মুছুন।
2. `kubectl -n rook-ceph patch cephcluster rook-ceph --type merge -p '{"spec":{"cleanupPolicy":{"confirmation":"yes-really-destroy-data"}}}'`
3. `kubectl -n rook-ceph delete cephcluster rook-ceph`, শেষ হওয়া পর্যন্ত অপেক্ষা
4. operator, common, crds মুছুন।
5. প্রতি node-এ `/var/lib/rook` মুছুন, disk খালি (`sgdisk --zap-all`)।

⭐ **CRD আগে মুছবেন না**, আর production-এ `dataDirHostPath`-এর backup রাখুন: ওখানেই MON।

---

## ✅ Checkpoint

1. WordPress ৩ pod একই folder চায়। কোন StorageClass?
2. PostgreSQL একা চায়। কোনটা?
3. Rook-এ pool-এর size বদলাবেন কোথায়?

<details><summary>উত্তর</summary>1. CephFS (RWX)। 2. RBD (RWO)। 3. `CephBlockPool` YAML-এ, toolbox-এ নয়।</details>

---

[⬅ পূর্ববর্তী: Proxmox, KVM/libvirt ও OpenStack-এর সাথে Ceph](23-proxmox-kvm-openstack.md) | [Course home](README.md) | [পরবর্তী: Monitoring ➡](25-monitoring-and-alerting.md)
