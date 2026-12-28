# Module 05: Admin panel চেনা ও প্রথম setup

[⬅ পূর্ববর্তী: ViciBox 13 দিয়ে আসল server বসানো](04-install-vicibox.md) | [Course home](README.md) | [পরবর্তী: User ➡](06-users-and-groups.md)

**Level:** Beginner · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Admin menu-র মানচিত্র](images/admin-map.svg)

## 5.1 দুটো দরজা

| পাতা | ঠিকানা | কার জন্য |
|---|---|---|
| **Admin** | `/vicidial/admin.php` | আপনি, manager |
| **Agent** | `/agc/vicidial.php` | যারা কথা বলে |
| Timeclock | `/agc/timeclock.php` | হাজিরা, ইচ্ছা হলে |

## 5.2 বাঁ দিকের menu: কোনটা কী

| Menu | ভেতরে কী | কোন module |
|---|---|---|
| **Reports** | Real-time, call, agent-এর হিসাব | 20, 21 |
| **Users** | মানুষ | 06 |
| **Campaigns** | অভিযানের নিয়ম, status, pause code, list mix | 10, 12 থেকে 14 |
| **Lists** | List, lead load, search, DNC, custom field | 09, 18, 22 |
| **Scripts** | Agent কী বলবেন তার লেখা | 18 |
| **Filters** | কোন lead বাদ যাবে (SQL) | 14 |
| **Inbound** | In-group, DID, Call Menu | 15, 16 |
| **User Groups** | দল ও অনুমতি | 06 |
| **Remote Agents** | বাইরের ফোনে agent | 23 |
| **Admin** | Phones, Carriers, Servers, System Settings, Audio Store | 07, 08 |

প্রতিটা ঘরের পাশে একটা ছোট **?** আছে। চাপলে ওই ঘরের ব্যাখ্যা খোলে। ⭐ এটাই VICIdial-এর সবচেয়ে ভালো manual, আর সবচেয়ে কম মানুষ পড়ে।

## 5.3 নতুন server-এ প্রথম ১০টা কাজ

| # | কোথায় | কী করবেন | কেন |
|---|---|---|---|
| ১ | Users → 6666 | নিজের জন্য **নতুন** level 9 user, তারপর 6666-এর Active: N | সবাই 6666 চেনে |
| ২ | Users → নিজের user | সব permission 1 | না দিলে menu-র অনেক কিছু দেখাই যাবে না |
| ৩ | Admin → System Settings | Default Phone Registration Password, Login Password, Server Password বদলান | নতুন ফোন এগুলোই পায় |
| ৪ | Admin → System Settings | User Password Minimum Length: 10 | দুর্বল password আটকায় |
| ৫ | Admin → Servers → আপনার server | Local GMT ঠিক কিনা | ভুল হলে ভুল সময়ে call |
| ৬ | Admin → Servers | Max Trunks, Max Calls per Second | নিচে দেখুন |
| ৭ | Admin → Phones | Default ফোনগুলোর password ([Module 07](07-phones.md)) | |
| ৮ | Admin → Carriers | Trunk ([Module 08](08-carrier-and-dialplan.md)) | |
| ৯ | Admin → Audio Store | আপনার আওয়াজের file | |
| ১০ | `vicibox` → Backups | প্রতি রাতের backup ([Module 29](29-backup-and-update.md)) | |

⚠️ ১ নম্বর কাজে আগে নতুন user দিয়ে login করে দেখুন সব ঠিক আছে, **তারপর** 6666 বন্ধ করুন। উল্টো করলে নিজেই বাইরে আটকে যাবেন।

## 5.4 Servers পাতার দরকারি ঘর

| ঘর | মানে | পরামর্শ |
|---|---|---|
| **Max Trunks** | এই server একসাথে সর্বোচ্চ কত outbound call করবে | Provider যত channel দিয়েছে তার বেশি নয় |
| **Max Calls per Second** | প্রতি সেকেন্ডে কত নতুন call (CPS) | Provider-এর সীমার নিচে, সাধারণত ৫ |
| **Local GMT** | Server-এর সময় অঞ্চল, DST বাদে | বাংলাদেশ: `6.00` |
| **Conferencing Engine** | MEETME বা CONFBRIDGE | নতুন install-এ CONFBRIDGE |
| **Generate conf files** | VICIdial নিজে Asterisk config লিখবে | Y |
| **Rebuild conf files** | এখনই আবার লেখো | কিছু আটকে গেলে Y করে submit |
| **Web Socket URL** | Browser ফোনের ঠিকানা | [Module 32](32-ssl-and-webphone.md) |
| **External Server IP** | Public IP | NAT থাকলে |

## 5.5 আপনি যা বদলান তা Asterisk-এ যায় কীভাবে

```
Admin পাতায় Submit
   └► database-এ লেখা, rebuild_conf_files = 'Y'
        └► cron-এর ADMIN_keepalive_ALL.pl (প্রতি মিনিটে) দেখে
             └► /etc/asterisk/*-vicidial.conf লেখে, reload দেয়
```

⭐ তাই ফোন বা carrier বদলে **এক মিনিট অপেক্ষা** করুন। নতুনরা এখানেই "কাজ করছে না" ভেবে আরও দশটা জিনিস বদলে ফেলেন।

কাজ হয়েছে কিনা দেখা:

```bash
ls -l /etc/asterisk/*-vicidial*.conf
```

File-এর সময় এইমাত্রের হলে লেখা হয়ে গেছে।

## 5.6 কে কী বদলেছে: Admin Change Log

যেকোনো campaign, list বা user পাতার একদম নিচে "Click here to see Admin changes" link থাকে। কে, কখন, কোন ঘর বদলেছে সব লেখা। "কাল পর্যন্ত চলছিল" সমস্যার প্রথম জায়গা এটাই। Database-এ:

```sql
SELECT event_date, user, event_section, event_type, record_id, event_code
FROM vicidial_admin_log ORDER BY admin_log_id DESC LIMIT 20;
```

## 5.7 নামের নিয়ম আগে ঠিক করুন

পরে শত শত campaign আর list হবে। প্রথম দিন থেকে নিয়ম মানলে বাঁচবেন:

| জিনিস | নিয়ম | উদাহরণ |
|---|---|---|
| User | ৪ সংখ্যা, একবার কাউকে দিলে আর কাউকে নয় | `1001` |
| Phone | `cc` + সংখ্যা | `cc101` |
| Campaign ID | ৮ অক্ষরের মধ্যে, বড় হাতের | `EDU01` |
| List ID | সংখ্যা, সামনে campaign-এর code | `1001`, `1002` |
| In-group | কাজের নাম | `SUPPORT_BN` |

## ✅ Checkpoint

- [ ] Admin আর agent পাতার ঠিকানা মুখস্থ
- [ ] প্রতিটা menu-তে কী আছে মোটামুটি জানি
- [ ] নিজের level 9 user আছে, 6666 বন্ধ
- [ ] বদলের পর এক মিনিট লাগে কেন জানি

## 🧪 Practice

System Settings পাতার যেকোনো দশটা **?** চেপে পড়ুন। প্রতিটার জন্য এক লাইন বাংলা লিখুন। এই খাতাই ভবিষ্যতে interview-এ কাজে লাগবে।

---

[⬅ পূর্ববর্তী: ViciBox 13 দিয়ে আসল server বসানো](04-install-vicibox.md) | [Course home](README.md) | [পরবর্তী: User ➡](06-users-and-groups.md)
