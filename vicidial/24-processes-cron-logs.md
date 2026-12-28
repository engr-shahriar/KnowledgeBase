# Module 24: ভেতরের যন্ত্রপাতি: screen, cron, log

[⬅ পূর্ববর্তী: AMD](23-amd-survey-remote-agents.md) | [Course home](README.md) | [পরবর্তী: Database ও দরকারি SQL ➡](25-database-and-sql.md)

**Level:** Advanced · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![VICIdial-এর আটটা কর্মী](images/processes.svg)

VICIdial একটা program নয়, একদল ছোট perl script, যারা **database-এর মাধ্যমে** কথা বলে। কে কোন কাজ করে জানলে যেকোনো রোগ আধা ঘণ্টায় ধরা যায়।

## 24.1 আটটা কর্মী

```bash
screen -ls | grep AST
```

```
	573.ASTVDauto	(Detached)
	567.ASTsend	(Detached)
	564.ASTupdate	(Detached)
	584.ASTfastlog	(Detached)
	576.ASTConfUpdater	(Detached)
	579.ASTVDremote	(Detached)
	582.ASTVDadapt	(Detached)
	570.ASTlisten	(Detached)
```

| Screen | Script | কাজ | মরলে কী দেখবেন | Keepalive |
|---|---|---|---|---|
| `ASTupdate` | `AST_update.pl` | কোন channel চলছে, database-এ লেখে | "No one is in your session", LAGGED | 1 |
| `ASTsend` | `AST_manager_send.pl` | Database-এর হুকুম Asterisk-কে দেয় | Hangup, transfer কিছুই কাজ করে না | 2 |
| `ASTlisten` | `AST_manager_listen...pl` | Asterisk-এর খবর database-এ আনে | Manual dial আটকে থাকে | 2 |
| `ASTVDauto` | `AST_VDauto_dial.pl` | ⭐ Hopper থেকে call করে | Agent READY, call নেই | 3 |
| `ASTVDremote` | `AST_VDremote_agents.pl` | Remote agent-দের login ধরে রাখে | Remote agent-এ call যায় না | 4 |
| `ASTVDadapt` | `AST_VDadapt.pl` | Predictive level বদলায়, stats | Dial level নড়ে না | 5 |
| `ASTfastlog` | `FastAGI_log.pl` | Call-এর হিসাব লেখে (port 4577) | Log ফাঁকা, status `NEW` থেকে যায় | 6 |
| `ASTConfUpdater` | `AST_conf_update...` | খালি conference ছাড়ায় | Session শেষ হয়ে যায় | C |

একাধিক server থাকলে আরও `7` (FILL), Timeclock-এর `9`, email-এর `E` ইত্যাদি ([Module 30](30-cluster.md))। কোনগুলো চলবে তা `/etc/astguiclient.conf`-এ:

```
VARactive_keepalives => 1234568C
```

## 24.2 Screen-এ ঢোকা ও বেরোনো

```bash
screen -r ASTVDauto      # ঢোকা
# বেরোনো: Ctrl+A চেপে ছেড়ে, তারপর D
```

⚠️ **কখনো Ctrl+C নয়**, তাতে কর্মী মরে যায়। ভুলে মারলে এক মিনিটে নিজে ওঠে, কারণ:

```
* * * * * /usr/share/astguiclient/ADMIN_keepalive_ALL.pl
```

এই একটা cron-ই মরা কর্মী তোলে, আর conf file লেখে।

ASTVDauto-র log পড়া:

```
LABOUT 172.30.7.10: agents: 1 (READY: 1)    dial_level: 1     (1|0|0)   0|
LABOUT 172.30.7.10: Calls to place: 1 (1 - 0 [0 + 0|0|0|0]) 1
```

মানে: একজন agent READY, level 1, তাই ১টা call দরকার, এখন ০টা চলছে, অতএব ১টা করো। `Calls to place: 0 (1 - 1` দেখলে বুঝবেন দরকার ১, কিন্তু একটা call **এখনো চলছে বলে ধরা** আছে। আটকে থাকা call-এর এটাই চিহ্ন।

## 24.3 একটা click-এর যাত্রা

Agent **HANGUP CUSTOMER** চাপলেন:

1. Browser → `agc/manager_send.php`
2. PHP `vicidial_manager` table-এ একটা row লেখে: `status=NEW, action=Hangup`
3. `ASTsend` row-টা তুলে নেয়, AMI (port 5038) দিয়ে Asterisk-কে বলে, row হয় `SENT`
4. Asterisk কাটে। `ASTlisten` খবর পায়, row হয় `UPDATED` বা `DEAD`

তাই "বোতাম কাজ করে না" হলে:

```sql
SELECT status, COUNT(*) FROM vicidial_manager
WHERE entry_date > NOW() - INTERVAL 5 MINUTE GROUP BY status;
```

| দেখলেন | মানে |
|---|---|
| অনেক `NEW` জমে | `ASTsend` মরা বা ধীর |
| Originate-এর row `SENT`-এই আটকে, `UPDATED` হয় না | `ASTlisten` মরা (অন্য হুকুমে `SENT` থাকা স্বাভাবিক) |
| কিছুই নেই | Web থেকে database-এই পৌঁছায়নি |

## 24.4 Conf file নিজে লেখা হয়

`/etc/asterisk/`-এর `*-vicidial.conf` সব file **VICIdial লেখে**। Admin-এ ফোন বা DID বদলালে server-এর `rebuild_conf_files` হয় `Y`, পরের মিনিটে keepalive নতুন file লেখে আর Asterisk reload করে।

| File | কে মালিক |
|---|---|
| `extensions-vicidial.conf`, `pjsip-vicidial.conf`, `confbridge-vicidial.conf` | VICIdial ⛔ হাতে বদলাবেন না, মুছে যাবে |
| `extensions.conf`, `pjsip.conf` | আপনি, তবে update-এর আগে copy রাখুন |
| Admin → Servers → **Custom Dialplan Entry** | ⭐ নিজের dialplan লেখার সঠিক জায়গা |

এখনই লেখাতে:

```bash
mysql asterisk -e "UPDATE servers SET rebuild_conf_files='Y' WHERE server_ip='10.0.0.5'"
/usr/share/astguiclient/ADMIN_keepalive_ALL.pl --debug
```

## 24.5 Cron-এর দিনলিপি

| কখন | Script | কেন |
|---|---|---|
| প্রতি মিনিট | `ADMIN_keepalive_ALL.pl` | কর্মী ও conf |
| প্রতি মিনিট | `AST_VDhopper.pl -q` | Hopper ভরা ⭐ |
| প্রতি মিনিট | `AST_manager_kill_hung_congested.pl` | আটকে থাকা channel |
| ৩ মিনিটে | `AST_CRON_audio_*` | Recording ([Module 19](19-recording.md)) |
| ঘণ্টায় | `AST_cleanup_agent_log.pl` | Agent-এর সময়ের ভুল ঠিক |
| ঘণ্টায় | `AST_flush_DBqueue.pl` | পুরনো `vicidial_manager` মোছা |
| রাত ১, সকাল ৭ | `ADMIN_adjust_GMTnow_on_leads.pl` | Timezone ও DST |
| রাতে | `AST_DB_optimize.pl`, `AST_reset_mysql_vars.pl` | Table গোছানো |
| রাতে | `AST_agent_day.pl` | দিনের report |
| মাসে বা রোজ | `ADMIN_archive_log_tables.pl` | পুরনো log সরানো ([Module 25](25-database-and-sql.md)) |

⚠️ Cluster-এ hopper, optimize, GMTnow, cleanup, flush, archive **শুধু এক server-এ**। দুই server-এ hopper চললে একই lead দুবার call হয়।

## 24.6 Log কোথায়

| Folder | কী |
|---|---|
| `/var/log/astguiclient/vdautodial.DATE` | Dialer-এর সিদ্ধান্ত |
| `/var/log/astguiclient/hopper.DATE` | Hopper কেন ফাঁকা |
| `/var/log/astguiclient/VDadaptive-CAMP.DATE` | Predictive-এর অংক |
| `/var/log/astguiclient/action_*.DATE` | AMI-তে পাঠানো হুকুম |
| `/var/log/astguiclient/agiout.DATE` | AGI-র কথা (Server → **AGI Output** `BOTH` বা `FILE` হলে) |
| `/var/log/asterisk/messages` | Asterisk |
| `/var/log/apache2/error_log` | PHP |

```bash
cd /var/log/astguiclient
tail -f vdautodial.$(date +%F)
grep -h "READY: [1-9]" vdautodial.$(date +%F) | tail
```

Log-এ disk ভরে না যায়, তাই দেখার পর AGI Output আবার `NONE`।

## 24.7 নিরাপদে restart

| দরকার | করুন |
|---|---|
| একটা কর্মী আটকে | `screen -S ASTVDauto -X quit`, এক মিনিট অপেক্ষা (lab-এ ২০ সেকেন্ডে নিজে উঠেছে) |
| Asterisk | `vicibox` manager দিয়ে, বা agent-দের logout করিয়ে server reboot |
| শুধু `asterisk -rx "core restart now"` | ⚠️ চলা সব call কাটে, আর কর্মীদের সংযোগ ছেঁড়ে |

## ✅ Checkpoint

- [ ] আট কর্মীর নাম দেখে কাজ বলতে পারি
- [ ] Screen থেকে নিরাপদে বেরোতে জানি
- [ ] Hangup চাপলে কী কী ঘটে বলতে পারি
- [ ] কোন conf file হাতে বদলানো যাবে না জানি

## 🧪 Practice

Lab-এ ইচ্ছে করে একটা কর্মী মারুন: `docker compose exec vici screen -S ASTVDauto -X quit`। Agent READY রেখে দেখুন কী হয়। কত সেকেন্ডে আবার উঠল?

---

[⬅ পূর্ববর্তী: AMD](23-amd-survey-remote-agents.md) | [Course home](README.md) | [পরবর্তী: Database ও দরকারি SQL ➡](25-database-and-sql.md)
