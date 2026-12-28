# Module 34: Incident Response: "Hack হয়েছে!" এখন কী?

[⬅ পূর্ববর্তী: CIS Benchmark, OpenSCAP ও Ansible](33-compliance-ansible.md) | [Course home](README.md) | [পরবর্তী: Master Checklist ➡](35-step-by-step-checklist.md)

**Level:** Expert · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ (মহড়া)

---

## 34.1 প্রথম নিয়ম: ঘাবড়াবেন না, reboot দেবেন না

আগুন লাগলে দৌড়াদৌড়ি নয়, মহড়ায় শেখা ধাপ। **Reboot দিলে memory-র সব প্রমাণ মুছে যায়।** সাথে সাথে file মুছবেন না: প্রমাণ নষ্ট, আর hacker সাবধান।

ছয় ধাপ:

```
① প্রস্তুতি → ② শনাক্ত → ③ আটকানো → ④ নির্মূল → ⑤ ফেরা → ⑥ শেখা
 (আজই!)      (সত্যি?)    (ছড়াতে দিও না)  (মূল কারণ)    (পরিষ্কার)   (আর যেন না হয়)
```

---

## 34.2 ① প্রস্তুতি: আজই লিখুন

এক পাতার কাগজ, **ছাপিয়ে** রাখুন:

- কাকে ফোন করব (মালিক, hosting, আইনজীবী)
- Cloud console login কোথায়
- Backup কোথায়, password কোথায়
- কে সিদ্ধান্ত নেবে "site বন্ধ করো"
- গ্রাহককে কে, কী ভাষায় জানাবে

---

## 34.3 ② সত্যিই hack? লক্ষণ

| লক্ষণ | সম্ভাবনা |
|---|---|
| CPU ১০০%, অচেনা process | Miner |
| অচেনা user বা SSH key | প্রায় নিশ্চিত |
| `/tmp`, `/dev/shm`-এ চলমান program | প্রায় নিশ্চিত |
| অচেনা দেশে বাইরের connection | তদন্ত করুন |
| Log-এ ফাঁকা সময় | খুব সন্দেহজনক |
| Hosting-এর "abuse" mail | গুরুত্ব দিন |

---

## 34.4 প্রমাণ সংগ্রহ (কম ছোঁয়ায়) ⭐

ক্রম: যা আগে মুছে যায় তা আগে। Memory → network → process → disk।

```bash
sudo -i
D=/dev/shm/ir-$(hostname)-$(date +%s); mkdir -m 700 "$D"; cd "$D"

date -u                                   > 00-time.txt
{ w; last -Faiwx | head -50; }              > 01-logins.txt 2>&1
ps auxwwf                                 > 02-ps.txt
ss -tunap                                 > 03-net.txt
ls -l /proc/[0-9]*/exe 2>/dev/null        > 04-exe.txt
lsmod                                     > 05-modules.txt
nft list ruleset                          > 06-firewall.txt
systemctl list-units --all                > 07-units.txt
systemctl list-timers --all               > 08-timers.txt
for u in $(cut -d: -f1 /etc/passwd); do crontab -l -u "$u" 2>/dev/null | sed "s/^/$u: /"; done > 09-cron.txt
find / -xdev -mtime -7 -type f -not -path '/proc/*' -ls 2>/dev/null > 10-changed.txt
cp -a /root/.bash_history 11-root-history.txt 2>/dev/null
journalctl --since '14 days ago' -o export | gzip > 12-journal.gz
tar czf /dev/shm/ir.tgz -C /dev/shm "$(basename "$D")"; sha256sum /dev/shm/ir.tgz
```

তারপর `scp` দিয়ে **অন্য machine**-এ। `/dev/shm` RAM-এ, তাই disk-এর মুছে যাওয়া প্রমাণের উপর লেখা পড়ে না।

VM হলে সেরা উপায়: hosting panel থেকে **disk snapshot** (সম্ভব হলে memory সহ)।

⚠️ hacked server-এর `ps`, `ls` মিথ্যা বলতে পারে (rootkit)। Disk-এর কপি পরিষ্কার machine-এ mount (read-only) করে দেখাই নির্ভরযোগ্য।

---

## 34.5 ③ আটকানো

Server বন্ধ না করে **দ্বীপ** বানান: শুধু আপনার IP ঢুকতে পারবে, কিছু বের হবে না।

সবচেয়ে ভালো: cloud security group-এ সব in/out বন্ধ, শুধু আপনার IP। (Hacker root হলে host firewall বদলাতে পারে, cloud-এরটা পারে না।) না থাকলে:

```bash
nft -f - <<'EOF'
table inet quarantine {
    chain q_in  { type filter hook input  priority -300; policy drop; iif lo accept; ip saddr 198.51.100.10 tcp dport 22 accept; }
    chain q_out { type filter hook output priority -300; policy drop; oif lo accept; ip daddr 198.51.100.10 tcp sport 22 accept; }
    chain q_fwd { type filter hook forward priority -300; policy drop; }
}
EOF
```

`198.51.100.10`-এর জায়গায় **আপনার** IP। (IPv6 দিয়ে ঢুকে থাকলে `ip6 saddr`/`ip6 daddr` লাইনও দিন।)

সাথে সাথে: ওই server-এ থাকা **সব** password, API key, SSH key, DB password **অন্য পরিষ্কার machine থেকে** বদলান। ধরে নিন সব পড়া হয়ে গেছে।

---

## 34.6 ঢুকল কীভাবে? থাকল কীভাবে?

```bash
# সফল login
journalctl -u ssh | grep Accepted
# সব authorized_keys, কোনটা অচেনা?
find / -xdev -name 'authorized_keys*' -exec ls -l {} \; -exec cat {} \; 2>/dev/null
# নতুন user, UID 0
awk -F: '$3==0' /etc/passwd; ls -lt /etc/passwd*
# থেকে যাওয়ার জায়গা
ls -la /etc/cron* /var/spool/cron* /etc/systemd/system /etc/profile.d /etc/ld.so.preload 2>/dev/null
grep -rE '(curl|wget|base64 -d|/dev/tcp)' /etc/cron* /etc/systemd/system /etc/profile.d /home/*/.bashrc /root/.bashrc 2>/dev/null
# package-এর file বদলেছে?
debsums -cs 2>/dev/null || rpm -Va | grep '^..5'
# auditd থাকলে
ausearch -k identity -i; ausearch -k cron -i; ausearch -k systemd -i
```

**সময়রেখা** বানান:

| সময় (UTC) | ঘটনা | প্রমাণ |
|---|---|---|
| 02:14 | 203.0.113.9 থেকে `deploy` login | journal |
| 02:15 | `/tmp/.x/miner` নামানো | audit |
| 02:16 | নতুন cron | `/etc/cron.d/sys` |

---

## 34.7 ④–⑤ নির্মূল ও ফেরা

⭐ Hacker root পেয়ে থাকলে "পরিষ্কার" করার চেষ্টা করবেন না। কয়টা backdoor রেখেছে কেউ জানে না। **নতুন server বানান:**

1. নতুন OS, পুরো update
2. এই course-এর hardening (Module 35)
3. **ঢোকার পথটা বন্ধ** (patch, password বন্ধ...)
4. App code Git থেকে, hacked server থেকে নয়
5. Data backup থেকে, hack-এর **আগের** তারিখের
6. সব secret নতুন
7. দুই সপ্তাহ বাড়তি নজরদারি

---

## 34.8 ⑥ শেখা (কাউকে দোষ নয়)

এক সপ্তাহের মধ্যে এক পাতা: কী হলো, কখন জানলাম, কেন আগে জানিনি, কোন ৩টা বদল করলে আর হবে না, কে কবে করবে।

গ্রাহকের তথ্য গেলে আইনি জানানোর বাধ্যবাধকতা থাকতে পারে (যেমন GDPR-এ ৭২ ঘণ্টা); আইনজীবীর সাথে কথা বলুন। চুপ থাকা প্রায় সবসময় খারাপ সিদ্ধান্ত।

---

## 34.9 মহড়া (Tabletop)

তিন মাসে একবার, চা খেতে খেতে: *"এখন রাত ২টা। Hosting mail দিয়েছে, আপনার server থেকে হামলা হচ্ছে। প্রথম ১৫ মিনিটে কে কী করবে?"* কোথায় আটকালেন, সেটাই কালকের কাজ।

---

## ✅ Checkpoint

- [ ] Reboot কেন নয়
- [ ] ছয় ধাপ
- [ ] প্রমাণের ক্রম
- [ ] Quarantine firewall
- [ ] কেন নতুন করে বানানোই নিরাপদ

## 🧪 Practice

1. VM-এ নিজেই "hacker" হোন: অচেনা user, একটা cron, `/dev/shm`-এ চলমান `sleep`-এর কপি রাখুন। একদিন পর (বা বন্ধুকে দিয়ে) 34.4–34.6 দিয়ে সব খুঁজুন।
2. নিজের এক পাতার যোগাযোগ-কাগজ ছাপান।
3. netlab-এ quarantine বসিয়ে `test` চালান।

---

[⬅ পূর্ববর্তী: CIS Benchmark, OpenSCAP ও Ansible](33-compliance-ansible.md) | [Course home](README.md) | [পরবর্তী: Master Checklist ➡](35-step-by-step-checklist.md)
