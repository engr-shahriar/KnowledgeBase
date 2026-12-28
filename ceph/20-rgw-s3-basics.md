# Module 20: RGW: নিজের Amazon S3

[⬅ পূর্ববর্তী: CephFS Advanced](19-cephfs-advanced.md) | [Course home](README.md) | [পরবর্তী: RGW Advanced ➡](21-rgw-advanced.md)

**Level:** Intermediate · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ (mini-ceph)

---

## 20.1 Object storage কী? ⭐

পার্কিং valet ভাবুন। গাড়ি দিলেন, টোকেন পেলেন। কোথায় রাখল আপনার জানার দরকার নেই, টোকেন দেখালে গাড়ি ফেরত। S3-তে:

- **bucket** = একটা garage
- **object** = গাড়ি (file)
- **key** = টোকেন (নাম, যেমন `photos/2026/cat.jpg`)
- **access key + secret key** = আপনার পরিচয়

কোনো folder নেই; `/` শুধু নামের অংশ। File-এর মাঝখানে বদলানো যায় না, পুরোটা আবার রাখতে হয়।

**RGW** (RADOS Gateway) = Ceph-এর সামনে বসা web server যা S3-র ভাষা বোঝে। তাই AWS-এর জন্য লেখা software-এ শুধু ঠিকানা বদলালেই চলে।

---

## 20.2 চালু করা

```bash
ceph orch host label add ceph1 rgw
ceph orch host label add ceph2 rgw
ceph orch apply rgw main --placement="label:rgw count-per-host:1" --port=8000
ceph orch ps --daemon-type rgw
curl -s http://ceph1:8000
```

```
<?xml version="1.0" encoding="UTF-8"?><ListAllMyBucketsResult ...><Owner><ID>anonymous</ID>...
```

"anonymous" দেখলেই RGW বেঁচে আছে। Lab-এ RGW আগেই চলছে (`http://node1:8000`)।

---

## 20.3 User ⭐

```bash
radosgw-admin user create --uid=rahim --display-name="Rahim" --max-buckets=20
```

```
{
    "user_id": "rahim",
    "keys": [
        {
            "user": "rahim",
            "access_key": "0555B35654AD1656D804",
            "secret_key": "h7GhxuBLTrlhVUyxSPUKUV8r/2EI4ngqJxD7iBdBYLhwluN30JaT3Q=="
        }
    ],
```

```bash
radosgw-admin user list
radosgw-admin user info --uid=rahim
radosgw-admin key create --uid=rahim --key-type=s3 --gen-access-key --gen-secret     # নতুন key
radosgw-admin key rm --uid=rahim --key-type=s3 --access-key=0555B35654AD1656D804
radosgw-admin user suspend --uid=rahim
```

⚠️ এটা CephX user নয়। CephX = cluster-এর ভেতরের লোক, S3 user = দোকানের খদ্দের।

---

## 20.4 ব্যবহার: `aws` বা `s3cmd`

**AWS CLI:**

```bash
aws configure --profile ceph             # access key, secret key, region: default
aws --profile ceph --endpoint-url http://ceph1:8000 s3 mb s3://photos
aws --profile ceph --endpoint-url http://ceph1:8000 s3 cp cat.jpg s3://photos/
aws --profile ceph --endpoint-url http://ceph1:8000 s3 ls s3://photos/
aws --profile ceph --endpoint-url http://ceph1:8000 s3 sync ./docs s3://photos/docs/
```

**s3cmd (lab-এ আছে):**

```bash
AK=$(radosgw-admin user info --uid=rahim | jq -r '.keys[0].access_key')
SK=$(radosgw-admin user info --uid=rahim | jq -r '.keys[0].secret_key')
cat > ~/.s3cfg <<EOF
[default]
access_key = $AK
secret_key = $SK
host_base = node1:8000
host_bucket = node1:8000
use_https = False
EOF
s3cmd mb s3://photos
echo hello > hi.txt; s3cmd put hi.txt s3://photos/
s3cmd ls s3://photos/
s3cmd get s3://photos/hi.txt back.txt
```

**Python (boto3):**

```python
import boto3
s3 = boto3.client("s3", endpoint_url="http://node1:8000",
                  aws_access_key_id="AK", aws_secret_access_key="SK")
s3.upload_file("cat.jpg", "photos", "cat.jpg")
print(s3.generate_presigned_url("get_object",
      Params={"Bucket": "photos", "Key": "cat.jpg"}, ExpiresIn=600))
```

**Presigned URL** = ১০ মিনিটের জন্য বৈধ link, key না দিয়েও file দেওয়া যায় ⭐।

---

## 20.5 HTTPS + দুই server + এক ঠিকানা ⭐

`labs/specs/rgw-ha.yaml`-এর দ্বিতীয় অংশ `ingress`:

```yaml
service_type: ingress
service_id: rgw.main
placement: {label: rgw, count: 2}
spec:
  backend_service: rgw.main
  virtual_ip: 192.168.50.100/24
  frontend_port: 443
  monitor_port: 1967
  ssl: true
```

- **HAProxy** ভাগ করে দেয়: কে কোন RGW-তে যাবে।
- **Keepalived** একটা ভাসমান IP (`.100`) রাখে। যার কাছে আছে সে মরলে IP অন্যজনের কাছে লাফ দেয়।

Client শুধু `https://s3.example.com` জানে, DNS → `192.168.50.100`।

```bash
ceph orch apply -i rgw-ha.yaml --dry-run
ceph orch apply -i rgw-ha.yaml
curl -k https://192.168.50.100/
```

⚠️ `virtual_ip` খালি একটা IP হতে হবে, কোনো server-এর নিজের নয়।

### Bucket নাম URL-এ (`photos.s3.example.com`)

```bash
ceph config set client.rgw rgw_dns_name s3.example.com
ceph orch restart rgw.main
```

DNS-এ wildcard `*.s3.example.com` আর certificate-ও wildcard লাগবে। না পারলে client-এ "path style" চালু করুন।

---

## 20.6 Bucket দেখা ও quota

```bash
radosgw-admin bucket list
radosgw-admin bucket stats --bucket=photos | jq '{owner, num_shards, usage}'
radosgw-admin bucket limit check --uid=rahim

radosgw-admin quota set --quota-scope=user --uid=rahim --max-size=100G --max-objects=1000000
radosgw-admin quota enable --quota-scope=user --uid=rahim
radosgw-admin user stats --uid=rahim --sync-stats
```

ভরলে client পায় `403 QuotaExceeded`।

মোছা:

```bash
radosgw-admin bucket rm --bucket=photos --purge-objects     # ⚠️ ভেতরের সব সহ
radosgw-admin user rm --uid=rahim --purge-data              # ⚠️⚠️
```

💡 Object মুছলেও জায়গা সাথে সাথে ফেরে না। **Garbage collector** প্রায় ২ ঘণ্টা পরে মোছে: `radosgw-admin gc list --include-all | head`। তাড়া থাকলে `radosgw-admin gc process --include-all`।

---

## 🧪 অনুশীলন (mini-ceph)

1. User, bucket, file; তারপর presigned URL browser-এ খুলুন।
2. Quota ৫ object দিয়ে ৬টা রাখুন।
3. `rados -p default.rgw.buckets.data ls | head`: S3 object RADOS-এ কেমন দেখায়?

---

[⬅ পূর্ববর্তী: CephFS Advanced](19-cephfs-advanced.md) | [Course home](README.md) | [পরবর্তী: RGW Advanced ➡](21-rgw-advanced.md)
