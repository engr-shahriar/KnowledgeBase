# Module 31: DDoS ও IDS: ভিড়ের হামলা ও গোয়েন্দা

[⬅ পূর্ববর্তী: File Integrity, Rootkit ও Wazuh](30-integrity-malware-wazuh.md) | [Course home](README.md) | [পরবর্তী: Backup ও Ransomware ➡](32-backup-ransomware.md)

**Level:** Expert · **সময়:** ৩ ঘণ্টা · **Hands-on:** আংশিক

---

## 31.1 DDoS কী?

একটা দোকানে ১০,০০০ লোক পাঠানো হলো যারা কিছুই কিনবে না, শুধু দরজায় ভিড় করবে। আসল ক্রেতা ঢুকতেই পারে না।

| ধরন | উদাহরণ | কোথায় ঠেকে |
|---|---|---|
| রাস্তা ভরিয়ে দেওয়া (volumetric) | UDP/DNS amplification, শত Gbps | **শুধু provider/CDN** পারে |
| দরজার খাতা ভরানো (protocol) | SYN flood | syncookies, synproxy |
| ভেতরের কর্মীকে ব্যস্ত রাখা (application) | লাখ লাখ search request | nginx rate limit, WAF, cache |

⭐ সৎ কথা: আপনার রাস্তা ১ Gbps আর হামলা ৫০ Gbps হলে server-এর কোনো iptables নিয়মই কাজে আসবে না, রাস্তাই তো বন্ধ। তখন লাগে Cloudflare, AWS Shield, বা provider-এর scrubbing। **হামলার আগেই** ঠিক করে রাখুন কাকে ফোন করবেন।

---

## 31.2 Server-এ যা করা যায়

**১. Kernel**

```ini
net.ipv4.tcp_syncookies = 1
net.ipv4.tcp_max_syn_backlog = 8192
net.core.somaxconn = 4096
net.ipv4.tcp_synack_retries = 3
```

**২. nftables: প্রতি IP-র সীমা**

```nft
set conn_limit { type ipv4_addr; flags dynamic; size 65535; }
set syn_rate   { type ipv4_addr; flags dynamic, timeout; size 65535; timeout 1m; }

tcp dport { 80, 443 } ct state new add @conn_limit { ip saddr ct count over 100 } counter reject with tcp reset
tcp dport { 80, 443 } ct state new add @syn_rate { ip saddr limit rate over 50/second burst 100 packets } counter drop
```

| অংশ | মানে |
|---|---|
| `ct count over 100` | এই IP-র একসাথে ১০০-র বেশি connection |
| `limit rate over 50/second` | সেকেন্ডে ৫০টার বেশি নতুন |

এই দুটো `accept`-এর **আগে** বসবে।

**৩. nginx** rate limit ও timeout (Module 26), আর **cache**: প্রতিবার রান্না না করে তৈরি খাবার দেওয়া।

**৪. CDN-এর পেছনে থাকলে** 443 শুধু CDN-এর IP থেকে।

---

## 31.3 হামলা চলছে! প্রথম ১০ মিনিট

```bash
# কে সবচেয়ে বেশি connection খুলেছে
ss -Htn state established '( sport = :443 )' | awk '{print $4}' | sed 's/:[0-9]*$//' | sort | uniq -c | sort -rn | head
# আধা-খোলা connection (SYN flood)
ss -Htn state syn-recv | wc -l
# কোন পাতায় ভিড়
sudo tail -n 20000 /var/log/nginx/access.log | awk '{print $7}' | sort | uniq -c | sort -rn | head
# conntrack ভরে যাচ্ছে?
sysctl net.netfilter.nf_conntrack_count net.netfilter.nf_conntrack_max
```

| দেখলেন | করুন |
|---|---|
| কয়েকটা IP | blocklist set-এ দিন, timeout সহ |
| হাজার IP, একই পাতা | ওই পাতায় rate limit / cache / CDN challenge |
| `syn-recv` হাজার হাজার | syncookies নিশ্চিত, synproxy |
| Network card-ই ভর্তি | Provider-কে ফোন, CDN চালু |

নিজের office/monitoring block করে ফেলছেন না তো?

---

## 31.4 আপনিও যেন অস্ত্র না হন

খোলা DNS resolver, NTP, Memcached (11211/udp) দিয়ে hacker অন্যকে মারে, আপনার IP থেকে। বাইরে থেকে পরীক্ষা:

```bash
dig @198.51.100.20 example.com +short       # আপনি public DNS না হলে উত্তর আসা উচিত নয়
sudo nmap -Pn -sU -p 53,123,161,389,1900,11211 198.51.100.20
```

---

## 31.5 IDS/IPS: চিঠি পড়া গোয়েন্দা

| | কাজ |
|---|---|
| **IDS** | দেখে ও জানায় (CCTV + গোয়েন্দা) |
| **IPS** | দেখে ও আটকায় |

**Suricata** (8.x ধারা) সবচেয়ে জনপ্রিয় free পছন্দ:

```bash
sudo apt install suricata
sudo suricata-update                         # হামলার চেনা চেহারার তালিকা
sudo nano /etc/suricata/suricata.yaml        # HOME_NET ও interface ঠিক করুন
sudo suricata -T -c /etc/suricata/suricata.yaml       # -T = পরীক্ষা
sudo systemctl enable --now suricata
```

নিরীহ পরীক্ষা:

```bash
curl http://testmynids.org/uid/index.html
sudo tail /var/log/suricata/fast.log         # "GPL ATTACK_RESPONSE id check returned root"
```

Alert পড়া সহজ করতে: `jq 'select(.event_type=="alert") | {src_ip,dest_ip,sig:.alert.signature}' /var/log/suricata/eve.json`।

সীমা: HTTPS-এর ভেতরটা encrypted, Suricata সেটা পড়তে পারে না; কিন্তু কে কার সাথে, কোন domain-এ (SNI) কথা বলছে দেখে। IPS mode-এ যাওয়ার আগে অন্তত এক মাস IDS mode-এ মিথ্যা alarm কমান।

---

## 31.6 Load test: নিজের সীমা জানুন

নিজের staging server-এ (provider-এর নিয়ম মেনে):

```bash
ab -n 2000 -c 50 https://staging.example.com/
```

`-n` মোট, `-c` একসাথে কতজন। কোথায় ধীর হয় জানলে rate limit-এর সংখ্যা আন্দাজে নয়, হিসাবে বসবে।

---

## ✅ Checkpoint

- [ ] তিন ধরনের DDoS ও কোথায় ঠেকে
- [ ] Server একা কখন অসহায়
- [ ] `ct count` ও `limit rate over`
- [ ] প্রথম ১০ মিনিটের command
- [ ] IDS বনাম IPS

## 🧪 Practice

1. netlab-এ 31.2-এর দুই নিয়ম যোগ করে (সংখ্যা ছোট করে, যেমন ৩) hacker দিয়ে একসাথে ৫টা connection খুলুন।
2. নিজের server-এর জন্য এক পাতার "DDoS হলে" কাগজ বানান: ফোন নম্বর, login, ধাপ।
3. VM-এ Suricata বসিয়ে testmynids alert ধরুন।

---

[⬅ পূর্ববর্তী: File Integrity, Rootkit ও Wazuh](30-integrity-malware-wazuh.md) | [Course home](README.md) | [পরবর্তী: Backup ও Ransomware ➡](32-backup-ransomware.md)
