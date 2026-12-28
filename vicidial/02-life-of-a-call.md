# Module 02: ভেতরের ছবি: একটা call-এর জীবন

[⬅ পূর্ববর্তী: VICIdial কী](01-what-is-vicidial.md) | [Course home](README.md) | [পরবর্তী: নিজের PC-তে practice VICIdial ➡](03-practice-lab.md)

**Level:** Beginner · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![একটা outbound call-এর পথ](images/call-life.svg)

## 2.1 কেন ভেতরটা জানা দরকার

VICIdial-এ "call যাচ্ছে না" সমস্যার দশটা কারণ হতে পারে। ভেতরের পথটা জানলে আপনি আন্দাজ না করে ধাপে ধাপে দেখতে পারবেন কোথায় আটকেছে। এই একটা module পুরো course-এর মানচিত্র।

## 2.2 একটা outbound call, আট ধাপে

| # | কী হয় | কে করে | কোন table-এ |
|---|---|---|---|
| ১ | Lead list-এ বসে আছে, status `NEW` | আপনি load করেছেন | `vicidial_list` |
| ২ | Dial করার যোগ্য lead ছোট ঝুড়িতে আসে | `AST_VDhopper.pl` (প্রতি মিনিটে) | `vicidial_hopper` |
| ৩ | কতটা line লাগবে হিসাব, তারপর dial | `AST_VDauto_dial.pl` (প্রতি ২.৫ সেকেন্ডে) | `vicidial_auto_calls` |
| ৪ | Asterisk carrier-এর দিকে call পাঠায় | Asterisk | `call_log` |
| ৫ | গ্রাহক ধরলেন | Carrier জানায় | status `PU` |
| ৬ | Call যায় extension `8368`-এ, খালি agent খোঁজে | `agi-VDAD_ALL_outbound.agi` | `vicidial_live_agents` |
| ৭ | Agent-এর কান আর পর্দা একসাথে জাগে | Conference + web page | status `INCALL` |
| ৮ | Agent ফল লেখেন | `vicidial.php` | `vicidial_log`, `vicidial_agent_log` |

⭐ **Hopper** বোঝা সবচেয়ে জরুরি। List-এ ৫ লাখ নম্বর থাকতে পারে, কিন্তু hopper-এ থাকে শুধু সামনের কয়েক মিনিটের কয়েকশো। দোকানের গুদাম আর সামনের তাকের মতো।

## 2.3 Agent-এর ফোন কেন কাটে না

নতুনদের সবচেয়ে অবাক করা ব্যাপার: agent সকালে একবার ফোন ধরেন, তারপর সারাদিন ধরে রাখেন।

কারণ VICIdial প্রতি agent-কে একটা **conference room** দেয় (যেমন `9600051`)। গ্রাহকরা একে একে সেই ঘরে ঢোকেন আর বের হন। Agent-এর ফোন ঘরেই থাকে।

```
Agent-এর ফোন ──► [ Conference room 9600051 ] ◄── গ্রাহক ১ (কথা শেষ, বের)
                          ▲        ▲
                  Recording     Supervisor (Listen)
```

এতে লাভ:

- Call আসতে এক সেকেন্ডও দেরি হয় না।
- Supervisor চুপচাপ ঘরে ঢুকে শুনতে পারেন ([Module 20](20-realtime-and-monitoring.md))।
- তিনজনে কথা (3-way) খুব সহজ ([Module 17](17-transfer-3way-park.md))।

আগে এই ঘর বানাত **MeetMe**। এখন নতুন install-এ **ConfBridge** (ঘরের নম্বর `9600...`)। পুরনো forum-এ `8600051` দেখলে বুঝবেন সেটা MeetMe-র যুগ।

## 2.4 দুটো login, দুটো আলাদা জিনিস

| | Phone Login | User Login |
|---|---|---|
| কার পরিচয় | ফোনযন্ত্রের | মানুষের |
| উদাহরণ | `cc101` | `1001` (Rahim) |
| কেন লাগে | কোন ফোন বাজাতে হবে | কার নামে report হবে |

একই চেয়ারে সকালে রহিম আর বিকেলে করিমা বসলে phone login একই, user login আলাদা।

## 2.5 পেছনের কর্মচারীরা: screen আর cron

VICIdial-এর perl script গুলো দুভাবে চলে:

| ধরন | মানে | উদাহরণ |
|---|---|---|
| **cron** | ঘড়ি ধরে প্রতি মিনিটে চলে, শেষ হয় | `AST_VDhopper.pl` |
| **screen** | সারাক্ষণ চলতেই থাকে | `ASTVDauto`, `ASTupdate`, `ASTsend` |

Screen-এর process মরে গেলে cron-এর `ADMIN_keepalive_ALL.pl` এক মিনিটের মধ্যে আবার তোলে। পাহারাদারের মতো।

```bash
screen -ls
crontab -l | grep -v '^#' | head
```

| Command | মানে |
|---|---|
| `screen -ls` | এখন কোন কোন পেছনের program চলছে |
| `crontab -l` | কোন কাজ কখন নিজে চলে |

## 2.6 Inbound call-এর পথ

```
গ্রাহক ফোন করলেন
   └► DID (কোন নম্বরে করেছেন?)
        └► Call Menu (IVR, ইচ্ছা হলে)
             └► In-Group (লাইনে দাঁড়ানো)
                  └► খালি agent
```

এখানে hopper বা dial level কিছুই লাগে না। পুরোটা [Module 15](15-inbound.md) আর 16-এ।

## 2.7 কোন জিনিস কোথায় থাকে

| জিনিস | ViciBox-এ পথ |
|---|---|
| Perl script | `/usr/share/astguiclient/` |
| AGI script | `/var/lib/asterisk/agi-bin/` |
| মূল settings | `/etc/astguiclient.conf` |
| Admin web | `/srv/www/htdocs/vicidial/` |
| Agent web | `/srv/www/htdocs/agc/` |
| VICIdial-এর log | `/var/log/astguiclient/` |
| Asterisk config | `/etc/asterisk/` |
| Recording | `/var/spool/asterisk/monitorDONE/` |

⚠️ `/etc/asterisk/`-এর যে file-এর নামে `-vicidial` আছে (যেমন `extensions-vicidial.conf`) সেগুলো VICIdial নিজে লেখে। হাতে বদলালে মুছে যাবে।

## ✅ Checkpoint

- [ ] List থেকে agent পর্যন্ত আটটা ধাপ বলতে পারি
- [ ] Hopper কেন আছে জানি
- [ ] Agent-এর ফোন সারাদিন ধরা থাকে কেন জানি
- [ ] Phone login আর user login-এর পার্থক্য জানি

## 🧪 Practice

উপরের ছবিটা না দেখে কাগজে আঁকুন। তারপর প্রতিটা তীরের পাশে লিখুন: "এটা ছিঁড়লে কী দেখা যাবে?" যেমন ১ → ২ ছিঁড়লে hopper ফাঁকা। এই কাগজটা [Module 34](34-troubleshooting.md)-এ কাজে লাগবে।

---

[⬅ পূর্ববর্তী: VICIdial কী](01-what-is-vicidial.md) | [Course home](README.md) | [পরবর্তী: নিজের PC-তে practice VICIdial ➡](03-practice-lab.md)
