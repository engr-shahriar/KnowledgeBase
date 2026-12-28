# Module 15: CephX: User, Key ও অনুমতি

[⬅ পূর্ববর্তী: Erasure Coding](14-erasure-coding.md) | [Course home](README.md) | [পরবর্তী: RBD ➡](16-rbd-basics.md)

**Level:** Intermediate · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph)

---

## 15.1 কে তুমি, কী করতে পারো?

প্রতিটা client ও daemon-এর একটা নাম আর গোপন key। Key network দিয়ে যায় না; অঙ্কের প্রশ্ন-উত্তরে প্রমাণ হয়। এই ব্যবস্থার নাম **CephX**।

```bash
ceph auth ls
```

```
osd.0
	key: AQBYVDJrFlR4KBAA...
	caps: [mgr] allow profile osd
	caps: [mon] allow profile osd
	caps: [osd] allow *
```

নামের ধরন: `client.admin`, `client.proxmox`, `osd.3`, `mds.ceph2`। `client.` অংশ ছাড়া শুধু `proxmox`-কে বলে **ID**। অনেক command চায় `--id proxmox`, আর কেউ চায় `--name client.proxmox`।

---

## 15.2 User বানানো ⭐⭐

**RBD-র জন্য (Proxmox, KVM):**

```bash
ceph auth get-or-create client.proxmox \
  mon 'profile rbd' \
  osd 'profile rbd pool=vms' \
  mgr 'profile rbd pool=vms' \
  -o /etc/ceph/ceph.client.proxmox.keyring
```

| অংশ | মানে |
|---|---|
| `get-or-create` | না থাকলে বানাও, থাকলে সেটাই দাও |
| `mon 'profile rbd'` | মানচিত্র পড়া + পুরনো মৃত client-কে তাড়ানো |
| `osd 'profile rbd pool=vms'` | শুধু `vms` pool ⭐ |
| `-o file` | key file-এ রাখো |

**শুধু পড়ার backup user:**

```bash
ceph auth get-or-create client.backup mon 'profile rbd' osd 'profile rbd-read-only pool=vms'
```

**CephFS-এর জন্য** আলাদা সহজ command:

```bash
ceph fs authorize labfs client.rahim /data rw
```

```
[client.rahim]
	key = AQCqVDJrQKqsARAAncfOt...
	caps mds = "allow rw fsname=labfs path=/data"
	caps mon = "allow r fsname=labfs"
	caps osd = "allow rw tag cephfs data=labfs"
```

⚠️ `osd 'allow *'` বা admin key কোনো application-কে দেবেন না। একটা web server hack হলে পুরো storage যাবে।

### অনুমতির ভাষা

| লেখা | মানে |
|---|---|
| `r`, `w`, `x` | পড়া, লেখা, class method চালানো |
| `profile rbd` ⭐ | RBD-র জন্য তৈরি প্যাকেট |
| `pool=vms` | শুধু এই pool |
| `namespace=customer-a` | শুধু এই namespace |
| `tag cephfs data=labfs` | `labfs`-এর যেকোনো data pool |
| `allow *` | সব 🔴 |

---

## 15.3 পরীক্ষা, বদল, মোছা

```bash
rbd --id proxmox ls vms                    # কাজ করে ✅
rbd --id proxmox ls rbd                    # অন্য pool: Operation not permitted ✅
ceph auth get client.proxmox
ceph auth caps client.proxmox mon 'profile rbd' osd 'profile rbd pool=vms, profile rbd pool=vms-fast' mgr 'profile rbd'
ceph auth rm client.oldserver
```

⚠️ `ceph auth caps` **পুরোটা বদলে দেয়**, যোগ করে না। শুধু `osd` অংশ লিখলে `mon` অনুমতি উধাও, আর client আর ঢুকতেই পারবে না! আগে `auth get` দিয়ে দেখে নিন।

---

## 15.4 Key client machine-এ পৌঁছানো

```bash
ceph config generate-minimal-conf | ssh root@vmhost 'cat > /etc/ceph/ceph.conf'
ceph auth get client.proxmox      | ssh root@vmhost 'umask 077; cat > /etc/ceph/ceph.client.proxmox.keyring'
```

`generate-minimal-conf` দেয় ঠিক যেটুকু লাগে: fsid আর MON-এর ঠিকানা।

cephadm দিয়ে নিজে বিলি:

```bash
ceph orch client-keyring set client.backup label:backup
ceph orch client-keyring ls
```

---

## 15.5 Admin key হারিয়ে গেছে! 😱 (lab-এ করা) ⭐⭐

লক্ষণ:

```
auth: unable to find a keyring on /etc/ceph/ceph.client.admin.keyring...
[errno 2] RADOS object not found (error connecting to the cluster)
```

ভয় নেই। MON-এর নিজের একটা master key আছে, `mon.` নামে। MON server-এ root হলে:

```bash
ceph -n mon. -k /var/lib/ceph/mon/ceph-node1/keyring \
  auth get client.admin -o /etc/ceph/ceph.client.admin.keyring
ceph health
```

cephadm cluster-এ key থাকে `/var/lib/ceph/FSID/mon.ceph1/keyring`-এ, আর `cephadm shell --name mon.ceph1`-এর ভেতরে উপরের পথটাই।

💡 শিক্ষা দুই দিকে: (১) হারালে ফেরে। (২) **MON server-এ যার root আছে, পুরো Ceph তার।** ওই server গুলো আগলে রাখুন।

---

## 15.6 ২০২৬-এর বড় খবর: নতুন key ধরন `aes256k` ⭐⭐

CephX-এর পুরনো AES ব্যবহারে দুর্বলতা ধরা পড়ে (**CVE-2025-30156**)। ঠিক করা হয়েছে Squid **19.2.6**, Tentacle **20.2.4** ও Umbrella-য়, নতুন ধরনের key দিয়ে।

| আপনার কাজ | কে করে |
|---|---|
| ঠিক version-এ upgrade | আপনি |
| Daemon-দের key বদল (mon, osd, mds, mgr) | cephadm / Rook নিজে |
| **Client-দের key বদল** | **আপনি** ⚠️ |

এই অবস্থায় health-এ `AUTH_INSECURE_...` সতর্কতা দেখা স্বাভাবিক:

| Code | মানে |
|---|---|
| `AUTH_INSECURE_CLIENT_KEY_TYPE` | কিছু client-এর key পুরনো ধরনের |
| `AUTH_INSECURE_KEYS_ALLOWED` | পুরনো key এখনো গ্রহণ করা হচ্ছে |
| `AUTH_INSECURE_SERVICE_KEY_TYPE` | daemon-এর key পুরনো |

⚠️ **সবাইকে একবারে নতুন key দেবেন না।** Kernel client-এর (`rbd map`, `mount -t ceph`) পুরনো kernel নতুন key চেনে না:

| লাগবে | ন্যূনতম |
|---|---|
| Kernel | Linux 7.0, বা RHEL/Rocky/Alma 9.8, 10.2 |
| `ceph-common` | 19.2.6 / 20.2.4 |

না হলে mount বলবে `key type not supported` বা `Unknown error 524`। QEMU/Proxmox-এর librbd-তে kernel-এর শর্ত নেই, শুধু নতুন library।

নিরাপদ ক্রম:

```bash
ceph --format=json mon dump | jq -r '.auth_allowed_ciphers | map(.name) | join(",")'   # aes,aes256k দুটোই থাকুক
ceph auth ls | grep '^client'                 # কার কার key আছে, তালিকা করুন
# client একটা একটা করে upgrade, তারপর তার key বদল, তারপর পরের জন
```

সব client শেষ হলে তবেই পুরনোটা বন্ধ: `ceph mon set auth_allowed_ciphers aes256k`। Client-এর key বদলানোর হুবহু ধাপ: https://docs.ceph.com/en/latest/rados/configuration/auth-config-ref/

(এই অংশ official documentation থেকে; আমাদের lab-এর 20.2.0-এ এই সুবিধা নেই।)

---

## 🧪 অনুশীলন

1. `client.test` বানান শুধু `test` pool-এ `r` দিয়ে। `rados --id test -p test put x /etc/hosts` কী বলে?
2. Lab-এ admin keyring সরিয়ে ফেলে উদ্ধার করুন।
3. `ceph auth ls`-এ এমন কোনো client আছে যার `allow *`? তালিকা করুন।

---

[⬅ পূর্ববর্তী: Erasure Coding](14-erasure-coding.md) | [Course home](README.md) | [পরবর্তী: RBD ➡](16-rbd-basics.md)
