# Module 30: FusionPBX, multi-tenant ও বাকি module

[⬅ পূর্ববর্তী: Monitoring](29-operations.md) | [Course home](README.md) | [পরবর্তী: Capstone ➡](31-capstone-and-career.md)

**Level:** Expert · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![এক server, অনেক কোম্পানি](images/multitenant.svg)

## 30.1 FusionPBX: web panel

FreeSWITCH-এর উপর PHP + PostgreSQL-এর panel। FreePBX যেমন Asterisk-এর।

| FusionPBX ভালো যখন | খালি FreeSWITCH ভালো যখন |
|---|---|
| Client নিজে extension বানাবে | আপনার নিজের software আছে |
| অনেক কোম্পানি, এক server | বিশেষ call flow, AI, dialer |
| দ্রুত দাঁড় করাতে হবে | কম জিনিস, কম গর্ত |

Install (নতুন, খালি Debian 13/12 VM-এ, [তাদের নিয়ম](https://docs.fusionpbx.com/en/latest/getting_started/quick_install.html)):

```bash
wget -O pre-install.sh https://raw.githubusercontent.com/fusionpbx/fusionpbx-install.sh/master/debian/pre-install.sh
less pre-install.sh
sh pre-install.sh
cd /usr/src/fusionpbx-install.sh/debian && ./install.sh
```

শেষে domain, user, password ছাপে, লিখে রাখুন।

⚠️ যা জানা থাকলে রাত বাঁচে:

- Dialplan, user **database-এ**। `/etc/freeswitch`-এর XML হাতে বদলালে panel পরের save-এ মুছে দেয়
- Call flow-র অনেকটা **Lua**, `/usr/share/freeswitch/scripts/app/`-এ
- Panel-এর version আর FreeSWITCH-এর version মিলিয়ে update
- Panel internet-এ খুলবেন না: VPN বা IP তালিকা

FusionPBX এই course-এ চালিয়ে দেখা হয়নি। কিন্তু Module 01-26-এর সব জ্ঞান ভেতরে কী হচ্ছে বুঝতে সরাসরি কাজে লাগে।

## 30.2 Multi-tenant নিজে বানানো

"Tenant" মানে ভাড়াটে: এক building, আলাদা flat, আলাদা চাবি।

**১. প্রতি কোম্পানির domain** (`directory/alpha.xml`, [Module 08](08-directory-users.md)), DNS-এ `alpha.example.com` → আপনার IP

**২. `internal.xml`-এ** `force-register-domain`, `force-register-db-domain`, `force-subscription-domain` বাদ

**৩. প্রতি কোম্পানির context**, `dialplan/alpha.xml`:

```xml
<include>
  <context name="alpha">
    <extension name="local">
      <condition field="destination_number" expression="^(1\d{3})$">
        <action application="set" data="hangup_after_bridge=true"/>
        <action application="bridge" data="user/$1@alpha.example.com"/>
      </condition>
    </extension>
    <extension name="out">
      <condition field="destination_number" expression="^(01[3-9]\d{8})$">
        <action application="limit" data="hash tenant alpha 10 !USER_BUSY"/>
        <action application="set" data="effective_caller_id_number=09610000011"/>
        <action application="set" data="accountcode=alpha"/>
        <action application="bridge" data="sofia/gateway/provider1/88$1"/>
      </condition>
    </extension>
  </context>
</include>
```

**৪. DID ভাগ**, `public`-এ: `09610000011` → `1000 XML alpha`

⭐ প্রতিটা জিনিসে domain আলাদা রাখুন, না হলে এক কোম্পানির call আরেকজনের কাছে যায়:

| জিনিস | ভুল | ঠিক |
|---|---|---|
| Bridge | `user/1001` | `user/1001@${domain_name}` |
| Conference | `3000` | `3000-${domain_name}` |
| Queue | `support` | `support@alpha` |
| Park | `my_lot` | `lot-${domain_name}` |
| Recording | `/rec/x.wav` | `/rec/${domain_name}/x.wav` |
| Voicemail | সব `default` | `default ${domain_name} 1001` |

পরীক্ষা: alpha-র 1001 থেকে beta-র 1002-তে পৌঁছানোর **চেষ্টা করুন**। পারলে এখনো হয়নি।

## 30.3 বাকি module-এর মানচিত্র

| কাজ | Module | এক লাইনে |
|---|---|---|
| Fax | `mod_spandsp` | `rxfax`, `txfax`; T.38 থাকলে ভালো |
| লেখা message | `mod_sms` | SIP MESSAGE, chatplan |
| Least cost routing | `mod_lcr` | Database-এ দাম, সস্তা পথ আগে |
| Prepaid bill | `mod_nibblebill` | চলার মাঝে টাকা কাটে, শেষ হলে কাটা |
| Caller-এর নাম | `mod_cidlookup` | Web/DB থেকে |
| Video | `mod_av` | H264, video recording, meeting |
| Name দিয়ে খোঁজা | `mod_directory` | "নামের প্রথম তিন অক্ষর" |
| Redis | `mod_hiredis` | `limit`-এর হিসাব অনেক server-এ ভাগ (আলাদা build) |
| Kafka/RabbitMQ | `mod_amqp` | Event বড় system-এ (আলাদা build) |
| HTTP দিয়ে call flow | `mod_httapi` | আপনার web app XML ফেরত দেয় |

**Fax নেওয়া**, নমুনা:

```xml
<action application="answer"/>
<action application="playback" data="silence_stream://2000"/>
<action application="rxfax" data="/var/lib/freeswitch/fax/${uuid}.tif"/>
<action application="hangup"/>
```

VoIP-এ fax ভঙ্গুর: PCMA/PCMU ছাড়া চলে না, provider-এর T.38 আছে কি না আগে জিজ্ঞেস করুন।

**LCR** ছোট হলে module লাগে না, `|` দিয়ে ক্রম ([Module 07](07-dialplan-advanced.md)) যথেষ্ট।

এই টেবিলের module-গুলো পরিচয়ের জন্য, এই course-এ চালিয়ে দেখা হয়নি।

## 30.4 1.11-এ যা আর নেই

পুরনো guide-এ দেখলে সময় নষ্ট করবেন না: `mod_python` (এখন `mod_python3`), `mod_rayo`, `mod_radius_cdr`, `mod_cepstral`, `mod_portaudio`, `mod_isac`, `mod_mp4`, `mod_snom`। আপনার version-এ কী আছে:

```bash
fs_cli -x 'show modules' | cut -d, -f1,3 | sort -u | head -40
ls /usr/lib/freeswitch/mod/
```

## Practice

1. দুই tenant বানান, দুটোতেই `1001`। দুজন নিজের নিজের `1002`-কে call করুন, একে অন্যেরটা বাজে না প্রমাণ করুন।
2. আলাদা VM-এ FusionPBX বসিয়ে একটা extension বানান, তারপর `fs_cli -x 'xml_locate directory domain name <domain>'`-এ সেটা কেমন XML হয়েছে দেখুন।

**Checkpoint:** Multi-tenant-এ `bridge user/1001` লেখা কেন বিপজ্জনক?

---

[⬅ পূর্ববর্তী: Monitoring](29-operations.md) | [Course home](README.md) | [পরবর্তী: Capstone ➡](31-capstone-and-career.md)
