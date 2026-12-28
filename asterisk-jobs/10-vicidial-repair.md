# Module 10: VICIdial-এর সমস্যা সারানো (Job 49-57)

[⬅ পূর্ববর্তী: VICIdial বসানো](09-vicidial-setup.md) | [Course home](README.md) | [পরবর্তী: VICIdial-এর উপর software ➡](11-vicidial-integration.md)

**Level:** Advanced · **সময়:** ৬ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![VICIdial: call না এলে কোথায় দেখবেন](images/vicidial-fix.svg)

⭐ গোড়া থেকে শিখতে: [VICIdial course](../vicidial/README.md), এই বিষয়ে [VICIdial Module 34](../vicidial/34-troubleshooting.md)।

## 10.0 প্রথম ৬টা command, সব job-এ ⭐

```bash
date; timedatectl | grep -i zone
screen -ls
df -h / /var; free -m; uptime
systemctl status mariadb httpd apache2 --no-pager | grep -E '●|Active'
asterisk -rx 'sip show peers'
mysql -u cron -p asterisk -e "select server_ip, last_update, now() from server_updater"
```

| Command | কী বলে |
|---|---|
| `screen -ls` | VICIdial-এর perl process গুলো আছে? ফাঁকা হলে সেটাই সমস্যা |
| `uptime` | Load CPU core-এর চেয়ে বেশি হলে সব ধীর |
| `server_updater` | `last_update` আর `now()` প্রায় সমান হবে। পিছিয়ে থাকলে agent login বন্ধ |

`cron` user-এর password: `grep VARDB_pass /etc/astguiclient.conf`।

⚠️ `/var`-এ জায়গা শেষ হলে VICIdial-এর **সব ধরনের** অদ্ভুত সমস্যা হয়। তাই `df` আগে।

---

<a id="job-49"></a>

## 💼 Job 49: VICIdial login: Invalid Username/Password

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/apache/fix-vicidial-login-failure) | গড় bid $87 | ⚪ শেষ | ⭐⭐ | Client-এর VICIdial |

**দুটো আলাদা login আছে:** Phone login (ফোনের) আর User login (মানুষের)। আগে বলুন কোনটা মানছে না।

**ধাপ ১: user আসলেই আছে, চালু আছে?**

```sql
SELECT user, active, user_level, failed_login_count, last_login_date
FROM vicidial_users WHERE user = '1001';
SELECT login, dialplan_number, active, server_ip, protocol FROM phones WHERE login = 'cc101';
```

| যা দেখলেন | সমাধান |
|---|---|
| `active = N` | Admin → Users → Active: Y |
| `failed_login_count` ১০-এর কাছে | ভুল চেষ্টায় lock। ১৫ মিনিট অপেক্ষা, বা Admin-এ user খুলে reset |
| ফোনের `server_ip` ভুল | Server-এর IP বদলেছে। Phones-এ ঠিক করুন |
| সব ঠিক, তবু "Invalid" | Password-এ বিশেষ চিহ্ন। শুধু অক্ষর-সংখ্যা দিন |

**ধাপ ২: সবাই একসাথে ঢুকতে পারছে না?** তাহলে user নয়, server: password hashing-এর perl script, database বা disk। `System Settings`-এ `pass_hash_enabled` চালু থাকলে `bp.pl` চলা চাই (web folder-এর `agc/`-এর ভেতরে):

```bash
$(find /srv/www /var/www -name bp.pl 2>/dev/null | head -1) --pass=test1234
```

Hash ছাপা না হলে perl module নেই। এটাই কারণ।

**ধাপ ৩:** Admin → Reports → Admin Utilities-এ বা `vicidial_user_log`-এ কোন IP থেকে চেষ্টা হচ্ছে দেখুন। অচেনা IP হলে hack-এর চেষ্টা: firewall (Job 45)।

**প্রমাণ:** client-এর সামনে login, আর কারণ এক লাইনে লেখা।

---

<a id="job-50"></a>

## 💼 Job 50: Agent বারবার LAGGED হয়

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/ajax/fix-vicidial-system-lagging-heartbeat) | গড় bid $33 | ⚪ শেষ | ⭐⭐⭐ | Client-এর VICIdial |

**LAGGED মানে:** agent-এর browser প্রতি সেকেন্ডে server-কে "আছি" বলে। কিছুক্ষণ না বললে server তাকে LAGGED লিখে বের করে দেয়।

**ধাপ ১: একজন, না সবাই?**

```sql
SELECT user, COUNT(*) lagged FROM vicidial_agent_log
WHERE event_time >= CURDATE() AND sub_status = 'LAGGED' GROUP BY user ORDER BY lagged DESC;
```

| ধরন | কারণ |
|---|---|
| ১-২ জন | তাদের internet, Wi-Fi বা পুরনো PC |
| এক অফিসের সবাই | ওই অফিসের line |
| সবাই, একই মিনিটে | ⭐ Server: database আটকে গেছে |

**ধাপ ২: browser ঘুমিয়ে পড়ে।** Chrome পেছনের tab-কে ধীর করে দেয়। সমাধান: agent-এর tab আলাদা window-তে, Chrome → Settings → Performance → "Always keep these sites active"-এ VICIdial-এর ঠিকানা।

**ধাপ ৩: server হলে, আটকানোর মুহূর্তে:**

```bash
mysql -e 'show full processlist' | grep -vi sleep | sort -k6 -n | tail
mysqladmin extended-status | grep -E 'Slow_queries|Table_locks_waited|Threads_connected'
iostat -x 2 5
```

| Command | মানে |
|---|---|
| `show full processlist` | এখন database কী করছে, কতক্ষণ ধরে |
| `Table_locks_waited` | কতবার লাইনে দাঁড়াতে হয়েছে |
| `iostat -x` | `%util` ১০০-র কাছে = disk হাঁপাচ্ছে |

**সাধারণ অপরাধী:** দিনের বেলা কেউ ৬ মাসের বিশাল report চালিয়েছে। VICIdial-এর MyISAM table পুরোটা lock হয়ে যায়।

| সমাধান | |
|---|---|
| Report রাতে, বা **slave database** থেকে | সবচেয়ে ভালো |
| পুরনো log archive | `ADMIN_archive_log_tables.pl`, আগে backup, রাতে |
| HDD হলে SSD | |

**প্রমাণ:** আগের সপ্তাহের আর পরের সপ্তাহের LAGGED সংখ্যা।

---

<a id="job-51"></a>

## 💼 Job 51: Campaign চালু, তবু agent call পায় না

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/database-management/fix-vicidial-outbound-autodial-issue) | গড় bid $28 | ⚪ শেষ | ⭐⭐ | Client-এর VICIdial |

⭐ সবচেয়ে বেশি আসা প্রশ্ন। **Hopper থেকে শুরু**, ক্রমে নামুন:

```sql
SELECT campaign_id, status, COUNT(*) FROM vicidial_hopper GROUP BY 1,2;
SELECT list_id, active, campaign_id FROM vicidial_lists WHERE campaign_id = 'TEST';
SELECT status, COUNT(*) FROM vicidial_list WHERE list_id = 1001 GROUP BY status;
SELECT dial_method, auto_dial_level, dial_statuses, local_call_time, active, dial_timeout FROM vicidial_campaigns WHERE campaign_id = 'TEST';
```

| যা দেখলেন | কারণ | সমাধান |
|---|---|---|
| Hopper ফাঁকা, list active = N | তালিকা বন্ধ | Active: Y |
| Hopper ফাঁকা, সব lead `NA`, `B` | সবাইকে একবার call হয়ে গেছে | Campaign-এর Dial Statuses-এ `NA`, `B` যোগ, বা list reset |
| Hopper ফাঁকা, lead `NEW` | ⭐ সময়: `gmt_offset_now` বা Local Call Time | Lead-এর state/area code ঠিক? এখন ওখানে রাত? |
| Hopper-এ `READY` আছে, call যায় না | `auto_dial_level = 0` বা `ASTVDauto` মরা | Level ১, `screen -ls` |
| Call যায়, agent পায় না | Agent PAUSED, বা remote-এর carrier উত্তর দেয় না | Realtime report, Carrier Log |

**ধাপ ২: ASTVDauto মরে গেলে:**

```bash
/usr/share/astguiclient/ADMIN_keepalive_ALL.pl --debug
```

এটা cron থেকে প্রতি মিনিটে চলে আর যেটা মরেছে সেটাকে তোলে। Output-এ লেখা থাকে কেন তুলতে পারছে না।

**ধাপ ৩: Carrier Log দেখুন:**

```sql
SELECT hangup_cause, dialstatus, COUNT(*) FROM vicidial_carrier_log
WHERE call_date >= CURDATE() GROUP BY 1,2 ORDER BY 3 DESC;
```

সব `CONGESTION` বা `CHANUNAVAIL` হলে trunk-এর সমস্যা, VICIdial-এর নয় ([Module 05](05-trunks-and-phones.md))।

---

<a id="job-52"></a>

## 💼 Job 52: Dial ratio ঠিক করে ২০টা call একসাথে

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/sip/vicidial-dial-ratio-optimization) | গড় bid $138 | ⚪ শেষ | ⭐⭐ | Client-এর VICIdial |

**কেন ২০টা call একসাথে যায় না?** চারটা সীমার **সবচেয়ে ছোটটা** কাজ করে:

| সীমা | কোথায় | ২০ call-এর জন্য |
|---|---|---|
| Dial Level | Campaign | ১০ agent × ২ = ২০ |
| Max VICIDIAL Trunks | Admin → Servers | কমপক্ষে ৪০ (agent-এর line-ও গোনে) |
| VICIDIAL Balance / trunk সীমা | Servers | |
| Channel ও CPS | Provider | ২০ channel |
| Hopper Level | Campaign | ১০০ বা বেশি |

**ধাপ ১:** `dial_method = RATIO`, `auto_dial_level = 2`।

**ধাপ ২: দেখুন**

```bash
watch -n2 "asterisk -rx 'core show channels count'"
```

`watch -n2` = প্রতি ২ সেকেন্ডে আবার চালাও।

⚠️ Ratio বাড়ালে **drop** বাড়ে: মানুষ ধরল, agent নেই। আমেরিকায় প্রতি campaign-এ ৩০ দিনে ৩% সীমা। তাই `ADAPT_AVERAGE` আর `Drop Percentage Limit = 3` ভালো: VICIdial নিজে level কমায়।

হিসাব: ১০০ call, ৩০ জন মানুষ ধরে। ১০ agent-এর মধ্যে ৬ জন ব্যস্ত হলে ৪ জন খালি। Level বেশি হলে বাকিরা চুপচাপ "hello? hello?" বলবে।

**প্রমাণ:** Realtime report-এর screenshot: ২০ dialing, drop ৩%-এর নিচে।

---

<a id="job-53"></a>

## 💼 Job 53: Linode-এ VICIdial server পাওয়া যাচ্ছে না

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/dns/vicidial-linode-server-fix) | $8/ঘণ্টা | ⚪ শেষ | ⭐⭐ | Client-এর Linode |

**ধাপ ১: কে মরেছে?** বাইরে থেকে ভেতরে:

| পরীক্ষা | Command | না হলে |
|---|---|---|
| VM চালু? | Linode Cloud Manager-এ "Running" | Boot |
| Network? | `ping IP` | Linode Firewall, abuse-এ বন্ধ? Email দেখুন |
| SSH? | `ssh -v root@IP` | নিচের Lish |
| Web? | `curl -I http://IP/` | Apache |

**ধাপ ২: Lish console** (Linode-এর web থেকে সরাসরি পর্দা): SSH মরলেও ঢোকা যায়। দেখুন:

```bash
ip a; ip route; systemctl --failed; df -h
firewall-cmd --state; journalctl -b -p err --no-pager | tail
```

**ধাপ ৩: সাধারণ কারণ**

| কারণ | সমাধান |
|---|---|
| `fail2ban` বা firewall client-কেই আটকেছে | `fail2ban-client set sshd unbanip IP` |
| Disk ১০০% | Module 04-এর Job 1 |
| Update-এর পর নতুন kernel-এ network নেই | Linode Configuration-এ আগের kernel |
| Port 25 বা SIP abuse-এ Linode বন্ধ করেছে | Ticket-এর উত্তর দিন, server hack হয়েছে কি না দেখুন |

⭐ মেরামতের আগে Linode-এর **Snapshot** নিন।

**প্রমাণ:** কারণ, সমাধান, আর যেন আবার না হয় তার একটা alert।

---

<a id="job-54"></a>

## 💼 Job 54: সময় মেলে না, agent login বন্ধ

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [PeoplePerHour](https://www.peopleperhour.com/freelance-jobs/technology-programming/programming-coding/vicidial-asterisk-help-needed-4362411) | $273 | ⚪ শেষ | ⭐ | Client-এর VICIdial |

VICIdial-এ তিন জায়গায় সময় থাকে: Linux, PHP, আর database। তিনটা না মিললে "time synchronization" error আসে, agent ঢুকতে পারে না।

```bash
timedatectl
php -r 'echo date("Y-m-d H:i:s T"), "\n";'
mysql -e 'select now(), @@time_zone, @@system_time_zone'
```

তিনটা একই সময় দেখাতে হবে।

```bash
timedatectl set-timezone America/New_York
sed -i 's|^;*date.timezone.*|date.timezone = America/New_York|' "$(php -r 'echo php_ini_loaded_file();')"
systemctl restart mariadb && reboot
```

| অংশ | মানে |
|---|---|
| `s\|পুরনো\|নতুন\|` | বদলাও। `\|` ব্যবহার করলাম কারণ timezone-এ `/` আছে |
| `^;*` | সামনে `;` (বন্ধ করা line) থাকলেও ধরো |
| `php_ini_loaded_file()` | আসলে কোন php.ini পড়া হচ্ছে |

⚠️ `php` command আর web-এর PHP আলাদা php.ini পড়তে পারে। `phpinfo()` দিয়ে web-এরটা মেলান, দেখেই file মুছুন।

তারপর Admin → Servers → **Local GMT** (New York = `-5.00`), আর Daylight Saving নিজে সামলায়। শেষে chrony চালু রাখুন:

```bash
systemctl enable --now chronyd && chronyc tracking
```

`System time : 0.0000x seconds` = ঘড়ি ঠিক।

**প্রমাণ:** তিনটা সময় এক, agent ঢুকছে।

---

<a id="job-55"></a>

## 💼 Job 55: Linphone VICIdial-এ register হয় না

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/fix-linphone-connection-issue-fix) | $8/ঘণ্টা | ⚪ শেষ | ⭐ | Client-এর VICIdial + Windows |

**ধাপ ১: VICIdial-এ ফোনের আসল তথ্য:** Admin → Phones → `cc101`:

| Linphone-এর ঘর | VICIdial-এর ঘর |
|---|---|
| Username | Phone Extension |
| Password | **Registration Password** (Login Password নয়!) ⭐ |
| Domain | Server-এর IP |
| Transport | UDP |

VICIdial-এ একই ফোনের দুটো password। ৮০% সময় ভুল এটাই।

**ধাপ ২: server কী বলে?**

```bash
asterisk -rx 'sip show peers' | grep cc101
tail -f /var/log/asterisk/messages | grep -i cc101
```

| Log | মানে |
|---|---|
| `Wrong password` | Registration Password মেলে না |
| `No matching peer found` | ফোন নেই বা conf এখনো তৈরি হয়নি: ১ মিনিট অপেক্ষা, বা Servers → Rebuild conf files: Y |
| কিছুই আসে না | Firewall: ফোনের IP অনুমোদিত নয় |

**ধাপ ৩: Windows-এ:** Windows Firewall → Linphone অনুমতি। Codec-এ শুধু PCMU ও PCMA চালু।

**প্রমাণ:** Linphone-এ সবুজ, আর agent login করলে ফোন বাজে।

---

<a id="job-56"></a>

## 💼 Job 56: প্রতিদিনের VICIdial দেখাশোনা

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Freelancer](https://www.freelancer.com/projects/data-management/daily-vicidial-voip-admin-support) | $14/ঘণ্টা | ⚪ শেষ | ⭐ | Client-এর VICIdial |

মাসিক আয়ের কাজ। প্রতিদিন ১৫ মিনিটের রুটিন:

```bash
cat > /root/morning.sh <<'END'
#!/bin/bash
echo "== $(hostname) $(date)"
df -h / | tail -1
uptime
screen -ls | grep -c AST
mysql -Nse "select concat('calls yesterday: ',count(*)) from vicidial_log where call_date >= curdate()-interval 1 day and call_date < curdate()" asterisk
mysql -Nse "select concat('drops: ',round(100*sum(status in ('DROP','PDROP'))/count(*),1),'%') from vicidial_log where call_date >= curdate()-interval 1 day and call_date < curdate()" asterisk
find /var/spool/asterisk/monitorDONE -type f -mtime -1 | wc -l
END
chmod 700 /root/morning.sh && /root/morning.sh
```

| লাইন | চিন্তার সীমা |
|---|---|
| Disk | ৮০%-এর উপর |
| `screen` গোনা | আগের দিনের চেয়ে কম |
| Drops | ৩%-এর উপর (এটা সব call-এর হিসাব; আইনের ৩% শুধু মানুষ-ধরা call-এর উপর, VICIdial-এর drop report দেখুন) |
| Recording সংখ্যা | হঠাৎ শূন্য |

| কাজ | কত দিনে |
|---|---|
| নতুন agent, list, campaign | চাইলে, ৪ ঘণ্টার মধ্যে |
| Backup সত্যি ফেরে কি না | মাসে একবার |
| Report client-কে | প্রতি সোমবার, ৫ লাইন |

**Client-কে:** *"Every Monday you get a 5 line health report. If something breaks in between, I reply within 1 hour in your business hours."*

---

<a id="job-57"></a>

## 💼 Job 57: VICIdial-এ answer rate বাড়ানো

| কোথায় | দাম | অবস্থা | কঠিন কতটা | Server |
|---|---|---|---|---|
| [Upwork](https://www.upwork.com/freelance-jobs/freepbx/) | ঘণ্টা হিসাবে | 🔵 তালিকায় ছিল | ⭐⭐⭐ | Client-এর VICIdial |

⚠️ **সীমা:** এলাকার নম্বর সেজে প্রতিদিন নম্বর বদলানো, বা মালিকানাহীন caller ID দেখানো (spoofing) করবেন না। সেটা বেআইনি, আর নম্বর আরও দ্রুত spam হয়। ভালো পথগুলোই বেশি দিন টেকে:

| # | কাজ | কেন কাজ করে |
|---|---|---|
| ১ | নম্বরে প্রতিদিন কম call (৫০-১০০) | বেশি call = spam চিহ্ন |
| ২ | নম্বরগুলো নিজের নামে register: Free Caller Registry, CNAM | কোম্পানির নাম দেখায় |
| ৩ | Provider-এর STIR/SHAKEN **A** attestation | "এই নম্বর সত্যি ওদের" |
| ৪ | ঠিক সময়: নিজের data থেকে | নিচের SQL |
| ৫ | একই মানুষকে দিনে ১-২ বারের বেশি নয় | |
| ৬ | Ring ২২-২৫ সেকেন্ড | কম হলে ধরার আগেই কেটে যায় |
| ৭ | ভালো তালিকা: যারা নিজে ফোন চেয়েছে | ⭐ সবচেয়ে বড় প্রভাব |

**কোন ঘণ্টায় মানুষ ধরে**

```sql
SELECT HOUR(call_date) h, COUNT(*) calls,
       ROUND(100*SUM(length_in_sec > 0 AND status NOT IN ('A','AA','AM','AL','DROP'))/COUNT(*),1) human_pct
FROM vicidial_log WHERE call_date >= CURDATE() - INTERVAL 14 DAY GROUP BY h ORDER BY human_pct DESC;
```

`h` এখানে server-এর ঘণ্টা। গ্রাহক অন্য timezone-এ হলে বদলে নিন।

**প্রমাণ:** একটাই জিনিস বদলে এক সপ্তাহ মাপুন। সব একসাথে বদলালে কোনটায় কাজ হলো বোঝা যায় না।

---

## ✅ Checkpoint

- [ ] "Agent call পায় না" শুনলে প্রথম SQL কোনটা জানি
- [ ] Phone password আর Registration password-এর পার্থক্য জানি
- [ ] LAGGED: একজন হলে কী, সবাই হলে কী বলতে পারি
- [ ] Answer rate বাড়ানোর বৈধ ৫টা উপায় জানি

## 🧪 Practice

নিজের VICIdial VM-এ ইচ্ছা করে ভাঙুন: list inactive, `auto_dial_level=0`, timezone ভুল। প্রতিটা বন্ধুকে দিয়ে খুঁজে বের করান, সময় মাপুন।

---

[⬅ পূর্ববর্তী: VICIdial বসানো](09-vicidial-setup.md) | [Course home](README.md) | [পরবর্তী: VICIdial-এর উপর software ➡](11-vicidial-integration.md)
