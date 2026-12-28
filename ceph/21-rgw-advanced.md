# Module 21: RGW Advanced: Versioning, Policy, Lifecycle, Object Lock, Account

[⬅ পূর্ববর্তী: RGW](20-rgw-s3-basics.md) | [Course home](README.md) | [পরবর্তী: NFS, SMB ও NVMe-oF ➡](22-nfs-smb-nvmeof.md)

**Level:** Advanced · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph)

---

নিচের উদাহরণে:

```bash
export S3="aws --endpoint-url http://node1:8000"
```

(Lab-এর container-এ `aws` নেই, `boto3` আছে; নামগুলো একই: `put-bucket-versioning` → `put_bucket_versioning`।)

## 21.1 Versioning: ভুলে মোছা থেকে বাঁচা ⭐⭐

```bash
$S3 s3api put-bucket-versioning --bucket photos --versioning-configuration Status=Enabled
$S3 s3api list-object-versions --bucket photos --prefix cat.jpg
```

এখন মুছলে আসলে মোছে না, একটা **delete marker** (উপরে "মোছা" লেখা কাগজ) বসে। কাগজটা মুছলেই file ফেরে:

```bash
$S3 s3api delete-object --bucket photos --key cat.jpg --version-id MARKER_VERSION_ID
```

⚠️ সব version জায়গা খায়। Lifecycle দিয়ে পুরনো মুছুন।

---

## 21.2 Lifecycle: নিজে নিজে পরিষ্কার ⭐

`lc.json`:

```json
{
  "Rules": [
    {
      "ID": "clean",
      "Status": "Enabled",
      "Filter": {"Prefix": ""},
      "Expiration": {"ExpiredObjectDeleteMarker": true},
      "NoncurrentVersionExpiration": {"NoncurrentDays": 30},
      "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 7}
    },
    {
      "ID": "logs-90-days",
      "Status": "Enabled",
      "Filter": {"Prefix": "logs/"},
      "Expiration": {"Days": 90}
    }
  ]
}
```

```bash
$S3 s3api put-bucket-lifecycle-configuration --bucket photos --lifecycle-configuration file://lc.json
radosgw-admin lc list
radosgw-admin lc process --bucket photos       # এখনই চালাও
```

⭐ `AbortIncompleteMultipartUpload` **সব bucket-এ** দিন। বড় file আধা upload হয়ে ছিঁড়ে গেলে টুকরোগুলো অদৃশ্য হয়ে জায়গা খায়: "bucket-এ ১ TB, অথচ cluster-এ ৩ TB" রহস্যের সবচেয়ে সাধারণ কারণ।

`lc list`-এ `UNINITIAL` মানে এখনো একবারও চলেনি। Lifecycle রাতে চলে (default 00:00–06:00)।

---

## 21.3 Bucket policy: কে কী পারবে

`public/` folder সবার জন্য খোলা, বাকিটা গোপন:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": "*",
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::photos/public/*"
  }]
}
```

```bash
$S3 s3api put-bucket-policy --bucket photos --policy file://policy.json
curl -s http://node1:8000/photos/public/hi.txt          # hi ✅
curl -s http://node1:8000/photos/secret.txt             # AccessDenied ✅
```

আরেক user-কে শুধু পড়া: `"Principal": {"AWS": "arn:aws:iam:::user/karim"}`।

---

## 21.4 Object Lock: ransomware-এর যম ⭐⭐

Bucket **বানানোর সময়ই** চালু করতে হয়:

```bash
$S3 s3api create-bucket --bucket backups --object-lock-enabled-for-bucket
$S3 s3api put-object-lock-configuration --bucket backups --object-lock-configuration \
  '{"ObjectLockEnabled":"Enabled","Rule":{"DefaultRetention":{"Mode":"COMPLIANCE","Days":30}}}'
```

৩০ দিন ঐ version কেউ মুছতে পারবে না। Lab-এ চেষ্টার ফল: `AccessDenied ... forbidden by object lock`।

| Mode | কে তুলতে পারে |
|---|---|
| `GOVERNANCE` | বিশেষ অনুমতিওয়ালা |
| `COMPLIANCE` | **কেউ না**, মেয়াদ শেষ না হওয়া পর্যন্ত |

⚠️ ভুল করে `COMPLIANCE` ১০ বছর দিলে জায়গাটা ১০ বছর আটকা। আগে ১ দিন দিয়ে শিখুন। আর Ceph admin চাইলে পুরো pool মুছতে পারে; তাই এটা S3 key চুরি ঠেকায়, Ceph admin-key চুরি নয়।

---

## 21.5 Account ও IAM (Squid থেকে) 🆕

একটা কোম্পানিকে একটা **account** দিন, তার নিজের admin নিজের user বানাবে:

```bash
radosgw-admin account create --account-name=acme
radosgw-admin user create --uid=acme-root --display-name="ACME root" --account-id=RGW11111111111111111 --account-root --gen-secret --gen-access-key
```

এরপর ACME নিজেই `aws iam create-user`, `create-role`, policy চালায়। আপনাকে আর রোজ user বানাতে হয় না। নতুন installation হলে শুরু থেকেই account দিয়ে সাজান; পুরনো tenant-ভিত্তিক IAM বাতিলের পথে।

---

## 21.6 Bucket index ও sharding: বড় bucket-এর আসল সমস্যা ⭐

Bucket-এ কী কী আছে তার তালিকা থাকে **index** pool-এ, কয়েকটা **shard**-এ ভাগ। প্রতি shard-এ ১ লাখ object ভালো। বেশি হলে `LARGE_OMAP_OBJECTS` সতর্কতা ও ধীর `ls`।

```bash
radosgw-admin bucket limit check | jq -r '.[].buckets[] | [.bucket, .num_objects, .num_shards, .fill_status] | @tsv'
radosgw-admin reshard list
radosgw-admin bucket reshard --bucket=photos --num-shards=101      # হাতে (মৌলিক সংখ্যা)
```

RGW নিজেই বাড়ায় (dynamic resharding)। কোটি object আসবে জানলে আগে থেকেই বাড়িয়ে রাখুন। Reshard চলার সময় ওই bucket-এ write কিছুক্ষণ থামতে পারে।

⭐ `*.buckets.index` pool **অবশ্যই SSD/NVMe-তে**। HDD-তে রাখা S3 ধীর হওয়ার এক নম্বর কারণ।

---

## 21.7 Storage class: গরম ও ঠান্ডা

```bash
radosgw-admin zonegroup placement add --rgw-zonegroup default --placement-id default-placement --storage-class COLD
radosgw-admin zone placement add --rgw-zone default --placement-id default-placement --storage-class COLD --data-pool default.rgw.cold.data --compression zstd
```

তারপর RGW restart, আর lifecycle-এ `"Transition": {"Days": 30, "StorageClass": "COLD"}`। ৩০ দিন পরে file নিজে সস্তা EC/HDD pool-এ যায়।

---

## 21.8 আরও যা পারে

| জিনিস | এক কথায় |
|---|---|
| Server-side encryption | SSE-S3/KMS (Vault), SSE-C |
| Bucket notification | নতুন file এলে Kafka/AMQP/HTTP-তে খবর |
| STS, OIDC | Keycloak দিয়ে সাময়িক key |
| Multisite | দুই দেশে একই bucket (Module 32) |
| Static website | bucket থেকে website |
| Swift API | OpenStack-এর ভাষা |

⚠️ `S3 Select` 🆕 Umbrella 21.2.1 থেকে বন্ধ। নতুন কাজে ভরসা করবেন না।

---

## 🧪 অনুশীলন (mini-ceph)

1. Versioning চালু করে file মুছে ফেরান (boto3)।
2. Policy দিয়ে একটা folder public করুন, `curl` দিয়ে দুই দিক পরীক্ষা করুন।
3. Object Lock ১ দিন দিয়ে মোছার চেষ্টা করুন।

---

[⬅ পূর্ববর্তী: RGW](20-rgw-s3-basics.md) | [Course home](README.md) | [পরবর্তী: NFS, SMB ও NVMe-oF ➡](22-nfs-smb-nvmeof.md)
