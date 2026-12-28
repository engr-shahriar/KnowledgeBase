# Module 06: Dialplan-এর ভিত্তি

[⬅ পূর্ববর্তী: SIP](05-sip-rtp-sofia.md) | [Course home](README.md) | [পরবর্তী: Dialplan গভীরে ➡](07-dialplan-advanced.md)

**Level:** Beginner · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Dialplan কীভাবে মেলায়](images/dialplan-flow.svg)

## 6.1 চারটা স্তর

Dialplan মানে: **"এই নম্বর এলে এই কাজ করো"**-র তালিকা।

| স্তর | মানে | তুলনা |
|---|---|---|
| **context** | আলাদা ঘর | অফিসের ভেতর আর বাইরের গেট |
| **extension** | একটা নিয়ম, নামসহ | নিয়মের খাতার একটা পাতা |
| **condition** | কখন এই নিয়ম খাটে | "যদি..." |
| **action** | কী করবে | "...তাহলে" |

```xml
<extension name="lab_hello">
  <condition field="destination_number" expression="^7000$">
    <action application="answer"/>
    <action application="sleep" data="500"/>
    <action application="playback" data="ivr/ivr-hello.wav"/>
    <action application="hangup"/>
  </condition>
</extension>
```

পড়ুন এভাবে: "ডায়াল করা নম্বর ঠিক 7000 হলে: ধরো, আধা সেকেন্ড থামো, hello বাজাও, রাখো।"

⭐ `sleep 500` কেন? কিছু ফোনে call লাগার প্রথম কয়েকশ ms শব্দ কাটা যায়। ছোট বিরতি দিলে "হ্যালো"-র "হ্যা" হারায় না।

## 6.2 নিজের প্রথম extension

`/etc/freeswitch/dialplan/default/50_mine.xml`:

```xml
<include>
  <extension name="mine_time">
    <condition field="destination_number" expression="^7050$">
      <action application="answer"/>
      <action application="sleep" data="500"/>
      <action application="say" data="en CURRENT_TIME PRONOUNCED ${strepoch()}"/>
      <action application="hangup"/>
    </condition>
  </extension>
</include>
```

```bash
xmllint --noout /etc/freeswitch/dialplan/default/50_mine.xml
fs_cli -x reloadxml
```

`7050` ডায়াল করুন, server এখনকার সময় বলবে।

File-এর নামের সামনের **সংখ্যা** (`00_`, `50_`) ক্রম ঠিক করে। আগের নিয়ম আগে মেলে। Vanilla-র `99999_enum.xml` সবার শেষে।

## 6.3 Regex: নম্বর মেলানোর ভাষা

| লিখুন | মানে | মেলে |
|---|---|---|
| `^` | শুরু | |
| `$` | শেষ | |
| `\d` | যেকোনো একটা অঙ্ক | 0-9 |
| `\d{4}` | ঠিক চারটা অঙ্ক | 1001 |
| `\d+` | এক বা বেশি | 5, 55555 |
| `[3-9]` | 3 থেকে 9-এর একটা | 7 |
| `(...)` | ⭐ ধরে রাখো, পরে `$1` | |
| `(a\|b)` | a অথবা b | |
| `?` | আগেরটা থাকতেও পারে, না-ও পারে | |

বাস্তব উদাহরণ:

| Regex | মানে |
|---|---|
| `^(10[01][0-9])$` | 1000 থেকে 1019 (vanilla-র ভেতরের নম্বর) |
| `^(01[3-9]\d{8})$` | বাংলাদেশের মোবাইল |
| `^(?:\+?88)?(01[3-9]\d{8})$` | একই, সামনে `88` বা `+88` থাকলেও চলে, `$1`-এ শুধু 01... |
| `^9(\d+)$` | 9 চেপে বাইরে, `$1`-এ বাকিটা |
| `^00(\d+)$` | আন্তর্জাতিক |

🔴 `^` আর `$` ভুললে বিপদ। `expression="100"` লিখলে `01710012345`-ও মিলবে, কারণ ভেতরে 100 আছে।

Call না করেই পরীক্ষা:

```bash
fs_cli -x 'regex 8801711223344|^(?:\+?88)?(01[3-9]\d{8})$|$1'
```

## 6.4 সবচেয়ে দরকারি application

| Application | কাজ |
|---|---|
| `answer` | Call ধরো |
| `playback` | শব্দের file বাজাও |
| `sleep` | এত ms থামো |
| ⭐ `bridge` | অন্য কাউকে জোড়া দাও |
| `transfer` | অন্য নম্বরের নিয়মে পাঠাও (dialplan আবার শুরু থেকে) |
| `set` | Variable-এ মান রাখো |
| `voicemail` | Voicemail নাও |
| `ivr` | Menu চালাও |
| `echo` | কথা ফেরত দাও |
| `info` | সব variable log-এ ছাপো |
| `log` | নিজের কথা log-এ: `data="NOTICE এখানে এসেছি"` |
| `hangup` | কাটো, কারণসহ: `data="USER_BUSY"` |

## 6.5 Variable

```xml
<action application="set" data="hangup_after_bridge=true"/>
<action application="log" data="INFO ${caller_id_number} চাইছে ${destination_number}"/>
```

| Variable | মান |
|---|---|
| `${destination_number}` | কোন নম্বর চেয়েছে |
| `${caller_id_number}` | কে (⚠️ caller নিজে বানাতে পারে, বিশ্বাস করবেন না) |
| ⭐ `${sip_auth_username}` | কোন user password দিয়ে ঢুকেছে (বিশ্বাস করা যায়) |
| `${network_addr}` | কোন IP থেকে |
| `${uuid}` | এই leg-এর নম্বর |
| `${domain_name}` | Domain |

সব দেখতে: `7002` ডায়াল করুন, `fs_cli`-তে শত শত variable আসবে। ছাপায় `variable_sip_auth_username`, ব্যবহার করবেন `variable_` বাদ দিয়ে।

## 6.6 Log-এ dialplan পড়া

`/log 7` চালু রেখে 7000 ডায়াল করুন:

```
Dialplan: sofia/internal/1001@192.168.1.10 parsing [default->lab_hello] continue=false
Dialplan: ... Regex (PASS) [lab_hello] destination_number(7000) =~ /^7000$/ break=on-false
Dialplan: ... Action answer()
```

⭐ **`Regex (PASS)` আর `Regex (FAIL)`** খুঁজুন। "আমার extension চলে না"-র উত্তর ৯০% সময় এখানেই:

| দেখলেন | মানে |
|---|---|
| আপনার নামের line-ই নেই | File load হয়নি (`reloadxml`?), বা আগের কোনো নিয়ম মিলে গেছে, বা ভুল context |
| `(FAIL)` | Regex মেলেনি, `=~`-এর বামের আসল নম্বরটা দেখুন |
| `(PASS)` কিন্তু কাজ হয় না | নিয়ম ঠিক, নিচের application-এর error দেখুন |

⚠️ FreeSWITCH আগে **পুরো নিয়ম মিলিয়ে action-এর তালিকা বানায়**, তারপর চালায়। তাই এক extension-এ `set` করা মান সেই একই extension-এর নিচের `condition`-এ পাওয়া যায় না। সমাধান [Module 07](07-dialplan-advanced.md)-এ (`inline="true"`)।

## Practice

1. `7051` বানান: 1002-কে call দেবে, ২০ সেকেন্ডে না ধরলে voicemail। (`call_timeout=20`, তারপর `bridge`, তারপর `voicemail`)
2. Regex লিখুন যা শুধু `096` দিয়ে শুরু ১১ অঙ্কের নম্বর মেলায়, `regex` command-এ প্রমাণ করুন।
3. [Module 04](04-first-call.md)-এর 2050 user-কে call করার নিয়ম লিখুন।

**Checkpoint:** Log দেখে বলতে পারেন কোন extension মিলল আর কোনটা মেলেনি।

---

[⬅ পূর্ববর্তী: SIP](05-sip-rtp-sofia.md) | [Course home](README.md) | [পরবর্তী: Dialplan গভীরে ➡](07-dialplan-advanced.md)
