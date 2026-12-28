# Module 34: সমস্যা সারানো: লক্ষণ ধরে গাছ

[⬅ পূর্ববর্তী: VICIdial-এর সাথে AI](33-ai-with-vicidial.md) | [Course home](README.md) | [পরবর্তী: Scratch install ➡](35-scratch-install.md)

**Level:** Expert · **সময়:** ২.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![রোগ ধরার গাছ](images/troubleshoot.svg)

ফোন এলো: "কিছুই কাজ করছে না!" ঘাবড়াবেন না। প্রায় প্রতিটা রোগ দশটার একটা।

## 34.1 প্রথম দুই মিনিট, সব রোগে

তিনটা প্রশ্ন: **একজনের, না সবার? কখন থেকে? তার আগে কী বদলেছে?**

```bash
df -h | grep -vE 'tmpfs|udev'                       # disk ভরা?
uptime; free -h | head -2
screen -ls | grep -c AST                            # ৮ (বা keepalive অনুযায়ী)
systemctl is-active mariadb apache2 asterisk 2>/dev/null
asterisk -rx "core show channels count"
asterisk -rx "pjsip show registrations"
mysql asterisk -e "SELECT NOW()"; date              # দুটো এক?
```

**Disk ১০০%** একাই অর্ধেক "সব বন্ধ"-এর কারণ।

## 34.2 Agent READY, কিন্তু call আসে না ⭐

উপর থেকে নিচে, প্রথম "না"-তেই থামুন:

| # | প্রশ্ন | দেখার উপায় | না হলে |
|---|---|---|---|
| ১ | Campaign Active, Dial Method `MANUAL` নয়, level > ০? | Campaign পাতা | ঠিক করুন |
| ২ | Hopper-এ lead আছে? | "leads in the hopper" link | নিচে 34.3 |
| ৩ | `ASTVDauto` চলছে? | `screen -ls` | এক মিনিট, না উঠলে `ADMIN_keepalive_ALL.pl --debug` |
| ৪ | Dialer কী ভাবছে? | `tail -f /var/log/astguiclient/vdautodial.$(date +%F)` | `Calls to place: 0 (1 - 1`: আটকে থাকা call, 34.5 |
| ৫ | Call যাচ্ছে, লাগছে না? | Carrier Log Report | 34.4 |
| ৬ | লাগছে, agent পায় না? | `AA` বেশি? `DROP` বেশি? | AMD ([Module 23](23-amd-survey-remote-agents.md)), AGI |
| ৭ | Agent শুধু inbound বেছেছেন? | Login-এ **BLENDED CALLING** টিক | আবার login ⭐ অনেকবার এটাই |

## 34.3 Hopper ফাঁকা

- [ ] List **Active** আর এই campaign-এর?
- [ ] Lead-এর status campaign-এর **Dial Statuses**-এ আছে?
- [ ] `called_since_last_reset='N'` বাকি আছে? না হলে List reset
- [ ] **Local Call Time**: গ্রাহকের ওখানে এখন কটা? ⭐
- [ ] **Lead Filter** সব ফেলে দিচ্ছে?
- [ ] Call Count Limit পূর্ণ?
- [ ] `AST_VDhopper.pl` cron চলছে?

```bash
/usr/share/astguiclient/AST_VDhopper.pl --campaign=LABOUT --debug | tail -40
```

```sql
SELECT status, called_since_last_reset, gmt_offset_now, COUNT(*) FROM vicidial_list
WHERE list_id=1001 GROUP BY 1,2,3;
```

## 34.4 Call লাগছে না

Carrier Log Report বা:

```sql
SELECT dialstatus, hangup_cause, sip_hangup_cause, sip_hangup_reason, COUNT(*)
FROM vicidial_carrier_log WHERE call_date>NOW()-INTERVAL 1 HOUR GROUP BY 1,2,3,4 ORDER BY 5 DESC;
```

| SIP | মানে | কী করবেন |
|---|---|---|
| `401`, `403` | পরিচয় বা টাকা বা caller ID | Balance, IP whitelist, নিজের কেনা CID |
| `404`, `484` | নম্বরের গড়ন ভুল | `1` লাগবে কি লাগবে না, `+` |
| `480`, `486` | ধরছে না, ব্যস্ত | স্বাভাবিক |
| `488` | Codec মেলেনি | `allow=ulaw` |
| `503` | Provider ভরা বা CPS বেশি | Max Calls per Second কমান |
| কিছুই নেই, `CHANUNAVAIL` | Trunk-এ পৌঁছায়ই না | Registration, firewall, dialplan prefix |
| `sip_hangup_cause` `0`, সব `CONGESTION` | Dialplan-এ pattern মেলে না | `asterisk -rx "dialplan show 912025550110@default"` |

নিজের চোখে: `sngrep` ([Asterisk Module 29](../asterisk/29-sngrep.md))।

## 34.5 আটকে থাকা call বা agent

Dialer ভাবছে call চলছে, আসলে নেই। (Lab-এ agent-এর browser মাঝপথে বন্ধ করে আমরা এটা পেয়েছি: কথা শেষ, তবু গ্রাহক খালি conference-এ বসে, নতুন call হয় না।)

```bash
asterisk -rx "core show channels concise" | head
asterisk -rx "confbridge list"
```

1. Users → সেই user → **User Status** → **EMERGENCY LOG AGENT OUT**।
2. সত্যি কেউ কথা বলছেন না নিশ্চিত হয়ে শুধু সেই channel: `asterisk -rx "channel request hangup PJSIP/trunk-0000001a"`।
3. রোজ হলে: agent-রা LOGOUT না করে browser বন্ধ করছেন। Training, আর Campaign → **Dead Call Max Seconds**।

## 34.6 "No one is in your session"

Agent-এর ফোন conference-এ নেই।

- [ ] Login-এর পর ফোন বেজেছিল, ধরেছেন?
- [ ] `asterisk -rx "pjsip show contacts" | grep cc101`: `Avail`?
- [ ] ফোনের entry-র **Server IP** যে dialer-এ register করা, সেটাই?
- [ ] `asterisk -rx "confbridge list"`: session `9600XXX` আছে? কোনোটাই কখনো তৈরি না হলে `asterisk -rx "module show like confbridge"`
- [ ] `ASTupdate` screen চলছে?

## 34.7 LAGGED

| ছক | কারণ |
|---|---|
| একজন | তাঁর WiFi, বা Chrome-এর tab পেছনে ([Module 31](31-performance.md)) |
| এক অফিসের সবাই | ওই অফিসের net |
| সবাই একসাথে | Database lock, বা server-গুলোর সময় আলাদা |

## 34.8 বাকি সাতটা, এক লাইনে

| লক্ষণ | প্রথমে দেখুন |
|---|---|
| এক পাশের শব্দ | External IP, RTP port 10000-20000 ([Asterisk Module 10](../asterisk/10-nat-codec-and-audio-quality.md)) |
| Dead air: ধরার পর নীরবতা | AMD, agent-এর সংখ্যা, transcoding |
| Recording নেই | [Module 19](19-recording.md)-এর পাঁচ ধাপ; নতুন Asterisk-এ `Monitor` application নেই |
| Recording link-এ 403 | Folder-এর অনুমতি বা SELinux label |
| Transfer-এ "No such extension" | 3-way dial prefix |
| Inbound আসে না | `asterisk -rx "pjsip set logger on"`, INVITE আসছে? DID হুবহু মেলে (`+1`, `1` সহ কিনা)? |
| Admin পাতা 500 | `/var/log/apache2/error_log`, disk, SELinux |
| Permission denied, অথচ `ls -l` ঠিক | `vicibox` → SELinux log। `setenforce 0` সমাধান নয় |
| Setting বদলালাম, ফোনে লাগল না | `rebuild_conf_files`, keepalive cron ([Module 24](24-processes-cron-logs.md)) |
| Table is marked as crashed | [Module 25](25-database-and-sql.md) |

## 34.9 রোগ ধরার পর

তিন লাইন লিখে রাখুন: **কী দেখা গেল, আসল কারণ, কী বদলালাম**। তিন মাস পর একই রোগে এই খাতাই আপনার সবচেয়ে দামি জিনিস।

ছবি-সহ আরও ৯টা আসল মেরামতের কাজ: [VICIdial-এর সমস্যা সারানো](../asterisk-jobs/10-vicidial-repair.md)।

## ✅ Checkpoint

- [ ] প্রথম দুই মিনিটের সাতটা command চালাতে পারি
- [ ] "READY কিন্তু call নেই"-এর সাত ধাপ ক্রমে বলতে পারি
- [ ] আটকে থাকা call চিনতে পারি
- [ ] `403` আর `503` আলাদা করতে পারি

## 🧪 Practice: ইচ্ছে করে ভাঙুন

Lab-এ একটা একটা করে ভাঙুন, পাঁচ মিনিট পর কারণ না জেনে নিজেই খুঁজে বের করুন (বন্ধুকে দিয়ে ভাঙালে আরও ভালো):

1. List `1001` inactive
2. `LABOUT`-এর Local Call Time এমন, যা এখন বন্ধ
3. `docker compose stop pstn`
4. Dial Prefix `9` থেকে `8`
5. `docker compose stop phones`
6. Campaign-এর Dial Statuses থেকে `NEW` বাদ

---

[⬅ পূর্ববর্তী: VICIdial-এর সাথে AI](33-ai-with-vicidial.md) | [Course home](README.md) | [পরবর্তী: Scratch install ➡](35-scratch-install.md)
