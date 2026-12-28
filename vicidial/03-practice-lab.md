# Module 03: নিজের PC-তে practice VICIdial (Docker)

[⬅ পূর্ববর্তী: ভেতরের ছবি](02-life-of-a-call.md) | [Course home](README.md) | [পরবর্তী: ViciBox 13 দিয়ে আসল server বসানো ➡](04-install-vicibox.md)

**Level:** Beginner · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Practice lab-এর তিনটা container](images/lab.svg)

আসল server কেনার আগে নিজের PC-তেই পুরো VICIdial চালান: agent login, auto dial, inbound, IVR, recording, API, সব। কোনো আসল নম্বরে call যায় না, এক পয়সাও খরচ নেই। ভাঙলে এক command-এ নতুন।

> ⚠️ এটা **শেখার** জিনিস। Password সবার জানা, SSL নেই, firewall নেই। Internet-এ খুলবেন না, আসল গ্রাহকের কাজে লাগাবেন না। আসল server: [Module 04](04-install-vicibox.md)।

## 3.1 কী লাগবে

| জিনিস | কমপক্ষে |
|---|---|
| RAM | 4 GB খালি |
| Disk | 5 GB |
| Docker | Windows-এ Docker Desktop, Linux-এ Docker Engine ([Containers course](../containers/README.md)) |
| Browser | Chrome বা Firefox |

Folder: [`labs/vici-lab/`](labs/vici-lab/)। Repo নামানো থাকলে:

```bash
cd KnowledgeBase/vicidial/labs/vici-lab
docker compose up -d --build
```

প্রথমবার ৩ থেকে ১০ মিনিট (Ubuntu, Asterisk 20, MariaDB, PHP আর VICIdial-এর code নামে)। পরের বার কয়েক সেকেন্ড।

```bash
docker compose ps
docker compose logs -f vici      # "== তৈরি" দেখা পর্যন্ত, তারপর Ctrl+C
```

⏳ তারপরও **১ থেকে ২ মিনিট** অপেক্ষা করুন। VICIdial-এর process গুলো cron তোলে, আর cron চলে প্রতি মিনিটে।

## 3.2 তিনটা container, তিনটা চরিত্র

| Container | কে সাজে | IP |
|---|---|---|
| `vici` | পুরো VICIdial: web, database, Asterisk, dialer | 172.30.7.10 |
| `pstn` | নকল provider আর ৪০ জন নকল গ্রাহক | 172.30.7.20 |
| `phones` | দুজন agent-এর ফোন, নিজে register করে নিজেই ধরে | 172.30.7.30 |

**গ্রাহকের নম্বরের শেষ অঙ্ক** বলে দেয় সে কী করবে। তাই ফল আগে থেকেই জানা, মেলানো সহজ:

| শেষ অঙ্ক | গ্রাহক | VICIdial-এ status |
|---|---|---|
| 0 থেকে 4 | ধরে, কথা বলে | Agent যা দেন |
| 5 | ধরে না | `NA` |
| 6 | ব্যস্ত | `AB` |
| 7 | নম্বর নেই | `ADC` |
| 8 | Answering machine | AMD ছাড়া agent-এর কাছেই আসে |
| 9 | ধরে, ৪ সেকেন্ডে কেটে দেয় | ফাঁকা agent না থাকলে `DROP` |

## 3.3 সব login এক জায়গায়

| কোথায় | User | Password |
|---|---|---|
| Admin: `http://localhost:8080/vicidial/admin.php` | `6666` | `LabAdmin2026` |
| Agent: `http://localhost:8080/agc/vicidial.php` | `1001`, `1002` | `LabAgent2026` |
| Agent-এর ফোন (login-এর প্রথম ধাপ) | `cc101`, `cc102` | `LabPhone2026` |
| API | `apiuser` | `LabApi2026` |

আগে থেকে সাজানো: campaign `LABOUT` (auto) ও `LABMAN` (manual), list `1001`-এ ৪০টা lead, in-group `SUPPORT`, DID `2025550190` (SUPPORT-এ যায়) আর `2025550191` (IVR `LABMENU`)।

## 3.4 প্রথম call, ৫ মিনিটে

**ধাপ ১।** Agent পাতা খুলুন। প্রথমে ফোন: `cc101` / `LabPhone2026` → **SUBMIT**।

**ধাপ ২।** তারপর User `1001` / `LabAgent2026`, Campaign ঘরে click করলে তালিকা আসে, `LABOUT` বাছুন → **SUBMIT**।

**ধাপ ৩।** "CLOSER INBOUND GROUP SELECTION" পাতায় **ADD ALL**, **BLENDED CALLING** ঘরে টিক, **SUBMIT**। টিক না দিলে শুধু inbound আসবে, outbound নয়।

**ধাপ ৪।** **YOU ARE PAUSED** বোতামে চাপুন → **YOU ARE ACTIVE**। কয়েক সেকেন্ডে:

![Lab-এ আসল live call: lead-এর তথ্য নিজে ভরে গেছে](images/shot-live-call.png)

আপনি কিছু dial করেননি। Hopper থেকে lead নিয়ে dialer call করেছে, গ্রাহক ধরেছে, তবেই আপনার কাছে এসেছে।

**ধাপ ৫।** **HANGUP CUSTOMER** → disposition বাছুন → **SUBMIT**। পরের call নিজে আসবে।

![Call শেষে disposition](images/shot-dispo.png)

🔇 Agent-এর "ফোন" এখানে একটা container, তাই আপনার কানে শব্দ আসবে না। শব্দ শুনতে recording শুনুন (3.6), বা নিজের softphone জুড়ুন (3.8)।

## 3.5 পেছনে কী হলো, নিজের চোখে

```bash
docker compose exec vici bash
```

ভেতরে ঢুকে:

```bash
screen -ls | grep AST
mariadb asterisk -t -e "SELECT phone_number,status,user,length_in_sec,term_reason FROM vicidial_log"
asterisk -rx "confbridge list"
tail -f /var/log/astguiclient/vdautodial*
```

আমাদের চালানো থেকে আসল ফল (দুজন agent, `LABOUT`):

```
+--------------+--------+------+------+--------------+
| phone_number | status | user | len  | term_reason  |
+--------------+--------+------+------+--------------+
| 2025550114   | SALE   | 1002 |    7 | AGENT        |
| 2025550115   | NA     | VDAD |    0 | NONE         |
| 2025550116   | AB     | VDAD |    0 | NONE         |
| 2025550117   | ADC    | VDAD |    0 | NONE         |
| 2025550118   | SALE   | 1001 |    6 | AGENT        |
| 2025550119   | DROP   | VDAD |    6 | ABANDON      |
| 2025550120   | SALE   | 1001 |    7 | AGENT        |
+--------------+--------+------+------+--------------+
```

লাইন ধরে পড়ুন: `VDAD` মানে কোনো agent পাননি, dialer নিজেই মীমাংসা করেছে। `...119` ধরেছিল, কিন্তু দুজন agent-ই তখন ব্যস্ত, তাই **DROP**। এই একটা status-ই predictive dialing-এর সবচেয়ে বড় চিন্তা ([Module 13](13-dial-methods-predictive.md), 22)।

## 3.6 Inbound, IVR আর recording

গ্রাহক সেজে call করুন (agent-কে ACTIVE রেখে):

```bash
# সরাসরি support line
docker compose exec pstn asterisk -rx "channel originate Local/2025550190@call-in extension s@human"
# IVR, চার সেকেন্ড পর নিজে ১ চাপে
docker compose exec pstn asterisk -rx "channel originate Local/2025550191@call-in extension s@press1"
```

৩ থেকে ৬ মিনিট পর recording তৈরি:

```bash
docker compose exec vici mariadb asterisk -t -e "SELECT filename,length_in_sec,location FROM recording_log"
```

`location`-এর IP `172.30.7.10`-এর বদলে browser-এ `localhost:8080` দিয়ে খুলুন।

## 3.7 এই lab বানাতে যা যা ভেঙেছিল

এগুলোই আসল server-এর রোগও, তাই মন দিয়ে পড়ুন:

| লক্ষণ | আসল কারণ | সমাধান (lab-এ করা আছে) |
|---|---|---|
| `ASTVDauto`, `ASTsend` উঠেই মরে যায়, log-এ "LISTENER DEAD" | নতুন Ubuntu-র `ps "%a"` লাইন ২৭ অক্ষরে কাটে, VICIdial ভাবে listener মরে গেছে | `ps -o pid=,args=` |
| Agent login হয়, কিন্তু conference নেই | `confbridge-vicidial.conf` ছিল না, তাই ConfBridge module load-ই হয়নি | Asterisk ওঠার আগে ফাঁকা file |
| গ্রাহক ধরে, agent-এর কাছে আসে না | `Can't locate Asterisk/AGI.pm` | `libasterisk-agi-perl` |
| Agent-এর ফোন 404 | ফোন আর provider এক IP থেকে, VICIdial ফোনকে trunk ভেবেছে | আলাদা IP |
| Recording-এর row আছে, file নেই | নতুন Asterisk-এ `Monitor` নেই | **Allow Recording DTMF Muting** চালু, তখন `MixMonitor` লাগে |
| Recording-এর link-এ 403 | `/var/spool/asterisk`-এ web server-এর ঢোকার অনুমতি নেই (`chmod o+x`) | start script-এ করা |
| Barge চাপলে কিছু হয় না | নতুন ফোনের dialplan number `102` আগে থেকে থাকা নমুনা ফোন `gs102`-এর সাথে এক | 8101, 8102 |
| Login-এ "Another live agent session was open" | আগের বার LOGOUT না করে browser বন্ধ | OK চাপুন, আর অভ্যাস বদলান |

⚠️ এর মানে: VICIdial-এর জন্য **ViciBox-ই** সোজা রাস্তা ([Module 04](04-install-vicibox.md))। সাধারণ Ubuntu-তে বসালে এই গর্তগুলো নিজে ভরতে হয় ([Module 35](35-scratch-install.md))।

## 3.8 ইচ্ছে হলে: নিজের কানে শোনা

Container-এর SIP port বাইরে খোলা নেই, ইচ্ছে করেই। Linux PC-তে softphone সরাসরি `172.30.7.10`-এ `cc101` / `LabPhone2026` দিয়ে register করতে পারে (আগে `docker compose stop phones`)। Docker Desktop-এ (Windows, Mac) container-এর IP-তে সরাসরি যাওয়া যায় না, সেখানে recording শুনুন। (এই অংশটা আমরা চালিয়ে দেখিনি।)

## 3.9 থামানো ও নতুন করে শুরু

```bash
docker compose stop          # বিরতি, সব থাকে
docker compose start
docker compose down -v       # ⚠️ সব মুছে একদম নতুন
docker compose up -d
```

## 3.10 এই lab-এ যা পরীক্ষা করা, যা নয়

| ✅ আসল call দিয়ে চালানো | ❌ চালানো হয়নি |
|---|---|
| Auto dial, manual dial, inbound, IVR | ViciBox ISO install |
| Recording (wav থেকে MP3) | আসল provider ও আসল নম্বর |
| 3-way, barge, whisper, callback | ViciPhone (webphone), SSL |
| Agent API ও non-agent API | একাধিক server-এর cluster |
| AMD, Dispo Call URL, backup ও restore | Survey, remote agent, 2FA |

## ✅ Checkpoint

- [ ] তিনটা container `Up`
- [ ] `screen -ls`-এ ৮টা `AST...`
- [ ] নিজে একটা auto dial call ধরেছি আর disposition দিয়েছি
- [ ] `vicidial_log`-এ নিজের call দেখেছি

## 🧪 Practice

1. দুটো আলাদা browser window-তে `1001` আর `1002` দিয়ে একসাথে ACTIVE হন। কতগুলো `DROP` হলো?
2. শেষ অঙ্ক 5, 6, 7-এর নম্বরগুলোর status উপরের table-এর সাথে মেলান।
3. `docker compose exec vici screen -r ASTVDauto` দিয়ে dialer-কে সরাসরি কাজ করতে দেখুন। বেরোতে `Ctrl+A` তারপর `D` (কখনো `Ctrl+C` নয়, তাতে dialer মরে যায়)।

---

[⬅ পূর্ববর্তী: ভেতরের ছবি](02-life-of-a-call.md) | [Course home](README.md) | [পরবর্তী: ViciBox 13 দিয়ে আসল server বসানো ➡](04-install-vicibox.md)
