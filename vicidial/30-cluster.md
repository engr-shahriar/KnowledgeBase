# Module 30: Cluster: ২০ থেকে ৫০০ agent

[⬅ পূর্ববর্তী: Backup](29-backup-and-update.md) | [Course home](README.md) | [পরবর্তী: Performance ➡](31-performance.md)

**Level:** Expert · **সময়:** ২.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![একটা cluster-এর নকশা](images/cluster.svg)

> এই module ViciBox 13-এর official manual আর VICIdial-এর code পড়ে লেখা। Cluster আমরা নিজেরা চালাইনি। কেনার আগে ছোট করে তিনটা VM-এ মহড়া দিন।

## 30.1 কখন ভাগ করবেন

| লক্ষণ | মানে |
|---|---|
| Agent ২০ পেরোচ্ছে | Express-এর শেষ সীমা |
| দুপুরে report চললে agent-এর পাতা জমে | Database আলাদা চাই |
| শব্দ কাটে, load average > core সংখ্যা | আরেকটা dialer চাই |
| একটা server গেলে পুরো ব্যবসা বন্ধ | Replica আর একাধিক dialer |

## 30.2 চার রকম server

| Role | কাজ | কী বেশি লাগে | কয়টা |
|---|---|---|---|
| **Database** | সব কিছুর মগজ | দ্রুত single core, RAM, NVMe | **একটাই** master, + replica |
| **Web** | Agent ও admin পাতা | Core | ~১৫০ agent-এ ১টা |
| **Telephony** (dialer) | Asterisk, call | Core, কম latency | ~২৫ agent-এ ১টা (predictive) |
| **Archive** | Recording | Disk | ১টা |

**হিসাব**, ১০০ agent, predictive level ৪:

```
Dialer  : ১০০ ÷ ২৫            = ৪টা, একটা মরলেও চলার জন্য ৫টা
Channel : ১০০ + ১০০×৪         = ৫০০ (dialer প্রতি ~১০০)
Bandwidth: ৫০০ × ১০০ kbps      = ৫০ Mbps দুই দিকে, G.711
DB      : ৮ core, ৩২ GB, NVMe
Web     : ১টা (২টা হলে ভালো)
```

Database শক্তিশালী করা যায়, **সংখ্যায় বাড়ানো যায় না**। তাই cluster-এর শেষ সীমা (~৪৫০ থেকে ৫০০ agent) database-ই ঠিক করে।

## 30.3 বসানোর ক্রম

`vicibox` → **Install Cluster**, এই ক্রমে, প্রতিটার পর reboot:

1. **Database** (`db1`): শুধু Database টিক।
2. **Web** (`web1`): Web টিক, **Master database IP**।
3. **Archive** (`arc1`): network card **internal** zone-এ, না হলে FTP আটকায়।
4. **Telephony** (`dial1`, `dial2`...): সবগুলোতে PJSIP।

- Hostname আলাদা হতেই হবে, আর সোজা: `db1`, `web1`, `dial1`। Server-এর নাম সিনেমার চরিত্রের নামে রাখলে রাত ৩টায় কেউ বুঝবে না কোনটা কী।
- সবার আলাদা **ভেতরের network** (1 Gbps+), এক জায়গায়। Database আর dialer দুই শহরে হলে চলবে না, latency ১ ms-এর নিচে চাই।
- সবার **সময় এক** (`chronyc tracking`)। ২ সেকেন্ড তফাতেও agent LAGGED হয়।
- সব server এক SVN revision-এ।

## 30.4 কোন কাজ শুধু এক জায়গায়

⭐ Cluster-এর সবচেয়ে বড় ভুল এখানেই। এগুলো দুই server-এ চললে একই lead দুবার call হয়, stats ভুল হয়:

| কী | কোথায় |
|---|---|
| Keepalive `5` (adapt), `7` (FILL), `E` (email) | এক server |
| Cron `AST_VDhopper.pl` | এক server |
| `ADMIN_adjust_GMTnow`, `AST_DB_optimize`, `AST_cleanup_agent_log`, `AST_flush_DBqueue`, archive | এক server |

পরীক্ষা, প্রতিটা server-এ:

```bash
hostname; crontab -l | grep -c '^[^#].*AST_VDhopper'; grep '^VARactive_keepalives' /etc/astguiclient.conf
```

সব মিলিয়ে hopper-এর যোগফল **১** হতে হবে।

## 30.5 Call কীভাবে ভাগ হয়

- Agent যে dialer-এই থাকুন, call যেকোনো dialer-এ আসতে পারে।
- অন্য dialer-এর call আসে server থেকে server-এ, ভেতরের IAX2 দিয়ে।
- Server → **Max Trunks**: প্রতি dialer-এর সীমা, আর **Max Calls per Second** (default ৫)।
- Server → **Balance Dialing** `Y`: এই dialer-এ agent না থাকলেও বা অন্যটার trunk শেষ হলে বাকি call এটা করে (keepalive 7, FILL)। **Balance Offlimits** দিয়ে কিছু trunk আলাদা রাখা যায়।
- **Active Agent Server** `N`: শুধু call করার server, agent login হবে না।
- Provider-এ **সব** dialer-এর IP whitelist করান।

Inbound DID সব dialer-এ সমান ভাগ করতে সামনে Kamailio বা provider-এর round-robin, আর একটা মরলে অন্যটায়।

## 30.6 Replica আর দুর্যোগ

**Slave database**: Install Cluster → Database → Settings → **Slave database**। কাজে লাগে:

- Report ওদিকে: System Settings → **Secondary Database Server**।
- Master মরলে জায়গা নেওয়া: `vicibox` → **Promote to master** (পুরনো master-এর IP-ও নেয়)।

⛔ Promote-এর আগে পুরনো master **সত্যি বন্ধ** করুন। একই IP-তে দুটো master উঠলে data দুভাগ হয়ে যায়।

⚠️ Replica backup **নয়**। ভুলে `DELETE` দিলে এক সেকেন্ডে replica-তেও মুছে যায়।

| মরল | কী হবে | সময় |
|---|---|---|
| একটা dialer | ওই agent-রা logout, অন্য dialer-এর ফোনে আবার login | ২ মিনিট |
| Web | সবাই আটকে, আরেকটা web না থাকলে | |
| Archive | Call চলে, recording dialer-এ জমে | টের পাবেন না |
| **Database** | **সব বন্ধ** | Promote ১০ থেকে ২০ মিনিট |

Agent-রা যাতে dialer বদলাতে পারেন: প্রত্যেকের প্রতি dialer-এ একটা ফোন, আর Admin → **Phone Aliases**, তখন একটাই login-এ যে dialer-এ কম ভিড় সেখানে যায়।

## 30.7 জোড়ার পর পরীক্ষা

- [ ] `vicibox` → Cluster panel: সবাই এক revision
- [ ] Reports → সব server সবুজ, সময় এক
- [ ] `dial1`-এর agent `dial2`-এর call পেয়েছেন
- [ ] Recording archive-এ, link খোলে
- [ ] একটা dialer বন্ধ করে দেখা
- [ ] Hopper cron ঠিক এক জায়গায়

## ✅ Checkpoint

- [ ] চার role আর ক্রম জানি
- [ ] নিজের দলের server-সংখ্যা হিসাব করতে পারি
- [ ] এক server-এর কাজগুলো মুখস্থ
- [ ] Replica কেন backup নয় বলতে পারি

## 🧪 Practice

৬০ agent, inbound আর predictive (level ৩) মেশানো। কোন server কয়টা, কত core, কত Mbps? কাগজে করুন, তারপর [Module 04](04-install-vicibox.md)-এর মাপের সাথে মেলান।

---

[⬅ পূর্ববর্তী: Backup](29-backup-and-update.md) | [Course home](README.md) | [পরবর্তী: Performance ➡](31-performance.md)
