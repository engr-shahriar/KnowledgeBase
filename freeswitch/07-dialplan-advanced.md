# Module 07: Dialplan গভীরে: শর্ত, সময়, failover

[⬅ পূর্ববর্তী: Dialplan-এর ভিত্তি](06-dialplan-basics.md) | [Course home](README.md) | [পরবর্তী: Directory ➡](08-directory-users.md)

**Level:** Intermediate · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 7.1 অনেক condition: `break` বোঝা

পরপর দুটো `<condition>` মানে **AND**:

```xml
<condition field="${toll_allow}" expression="domestic"/>
<condition field="destination_number" expression="^(01[3-9]\d{8})$">
  <action .../>
</condition>
```

"অনুমতি আছে **আর** নম্বর মোবাইলের, তাহলে..."

![condition আর break](images/conditions.svg)

| `break=` | মানে |
|---|---|
| `on-false` (default) | না মিললে এই extension ছাড়ো |
| `on-true` | মিললে এখানেই থামো |
| `always` | যা-ই হোক, এরপর আর condition দেখো না |
| ⭐ `never` | যা-ই হোক, পরের condition-ও দেখো |

**OR** চাইলে regex-এ `|`, অথবা:

```xml
<condition regex="any">
  <regex field="caller_id_number" expression="^1001$"/>
  <regex field="caller_id_number" expression="^1002$"/>
  <action application="set" data="vip=true"/>
</condition>
```

`<extension name="x" continue="true">` লিখলে মিললেও থামে না, পরের extension-ও দেখে। সবার জন্য একটা variable বসানোর সময় কাজে লাগে।

## 7.2 সময়ের শর্ত

```xml
<extension name="lab_hours">
  <condition field="destination_number" expression="^7010$"/>
  <condition wday="1-5" hour="9-17">
    <action application="transfer" data="7100 XML default"/>
    <anti-action application="answer"/>
    <anti-action application="playback" data="ivr/ivr-night_mode.wav"/>
    <anti-action application="voicemail" data="default ${domain_name} 1001"/>
  </condition>
</extension>
```

- `anti-action` মানে **না মিললে** যা করবে
- ⭐ `wday`: **রবিবার = 1**, সোম 2 ... শনি 7। বাংলাদেশের রবি-বৃহস্পতি = `1-5`
- `hour="9-17"` মানে ৯:০০ থেকে **১৭:৫৯**। ঠিক ৫টায় বন্ধ চাইলে `time-of-day="09:00-17:00"`

| আর যা যা | উদাহরণ |
|---|---|
| `mday` | `1-7` মাসের প্রথম সপ্তাহ |
| `mon` | `12` |
| `date-time` | `2026-12-16 00:00~2026-12-16 23:59` ছুটির দিন |

⚠️ Server-এর timezone দেখুন: `timedatectl`। Cloud server সাধারণত UTC-তে থাকে, তাহলে আপনার "সকাল ৯টা" আসলে বিকেল ৩টা। ঠিক করুন: `timedatectl set-timezone Asia/Dhaka`, তারপর FreeSWITCH restart।

## 7.3 Bridge: পাঁচ রকম জোড়া

![বেজে ওঠার তিন উপায়](images/bridge-modes.svg)

**ক. একজন, তারপর আরেকজন (failover)**

```xml
<action application="set" data="hangup_after_bridge=true"/>
<action application="set" data="continue_on_fail=true"/>
<action application="bridge" data="{originate_timeout=8}user/1001@${domain_name}"/>
<action application="bridge" data="{originate_timeout=8}user/1002@${domain_name}"/>
<action application="voicemail" data="default ${domain_name} 1001"/>
```

| Variable | কেন |
|---|---|
| ⭐ `hangup_after_bridge=true` | কথা শেষে B রাখলে A-ও শেষ। না দিলে কথা শেষে caller **voicemail-এ** চলে যায়! |
| `continue_on_fail=true` | প্রথমজন না ধরলে থেমে যেও না, পরের line চালাও |

**খ. একসাথে সবাই, যে আগে ধরে**

```xml
<action application="bridge" data="user/1001@${domain_name}:_:user/1002@${domain_name}"/>
```

🔴 **সব tutorial-এ যা লেখা, তাতে একটা ফাঁদ আছে।** প্রচলিত লেখা হলো কমা: `user/1001,user/1002`। তাতে দুই user-ই বাজে, কিন্তু প্রত্যেকের **শুধু প্রথম ফোনটা**। 1001-এর desk phone আর browser phone দুটোই login থাকলে একটা বাজে না। Log-এ চুপচাপ এই line:

```
Only calling the first element in the list in this mode.
```

`:_:` দিলে সবার সব ফোন বাজে। আমরা দুটোই চালিয়ে মিলিয়েছি।

**গ. Provider failover:** `|` দিয়ে: `sofia/gateway/provider1/88$1|sofia/gateway/provider2/88$1`

**ঘ. শুধু এক leg-এ setting:** `{...}` পুরো call-এ, `[...]` শুধু ওই একজনে:

```
{ignore_early_media=true}[leg_timeout=20]user/1001,[leg_delay_start=10]user/1002
```

1002 দশ সেকেন্ড **পরে** বাজতে শুরু করবে।

⚠️ `leg_delay_start` শুধু কমার সাথে কাজ করে। `:_:` দিয়ে লিখলে দেরি হয় না, দুজন একসাথে বাজে (পরীক্ষায় দেখা)। `:_:`-এর সাথে gateway-কে দেরি করাতে `{originate_delay_start=10000}`, এবার **ms**-এ।

**ঙ. ধরার আগে নিশ্চিত হওয়া** (মোবাইলের voicemail যেন "ধরেছে" না হয়):

```
{group_confirm_key=1,group_confirm_file=ivr/ivr-accept_reject.wav}sofia/gateway/provider1/8801711223344
```

মানুষ `1` চাপলে তবেই জোড়া লাগে।

## 7.4 ফল দেখে সিদ্ধান্ত

Bridge-এর পরে `${originate_disposition}`-এ ফল থাকে: `SUCCESS`, `USER_BUSY`, `NO_ANSWER`, `USER_NOT_REGISTERED`...

```xml
<action application="set" data="continue_on_fail=true"/>
<action application="bridge" data="user/1001@${domain_name}"/>
<action application="execute_extension" data="after_${originate_disposition} XML default"/>
```

```xml
<extension name="after_busy">
  <condition field="destination_number" expression="^after_USER_BUSY$">
    <action application="playback" data="ivr/ivr-call_cannot_be_completed_as_dialed.wav"/>
  </condition>
</extension>
```

⚠️ `continue_on_fail` না দিলে ব্যর্থ bridge-এর সাথে সাথেই call কেটে যায়, নিচের line আর চলে না।

`execute_extension` সেই extension চালিয়ে **ফিরে আসে**। `transfer` ফেরে না।

## 7.5 `inline="true"`: মিলানোর সময়েই চালাও

```xml
<condition field="destination_number" expression="^7060$" break="on-false">
  <action application="set" data="level=vip" inline="true"/>
</condition>
<condition field="${level}" expression="^vip$">
  <action application="log" data="NOTICE vip এসেছে"/>
</condition>
```

`inline` ছাড়া দ্বিতীয় condition ফাঁকা `level` দেখত, কারণ action চলে সব মেলানো শেষ হওয়ার **পরে**।

`inline` শুধু হালকা কাজের জন্য: `set`, `hash`, `lua` (শুধু হিসাব)। `playback`, `bridge` নয়।

## 7.6 সীমা ও ছোট স্মৃতি

**একসাথে কত call** (toll fraud ঠেকানোর প্রথম দেয়াল):

```xml
<action application="limit" data="hash outbound ${sip_auth_username} 2 !USER_BUSY"/>
```

একজন user-এর তৃতীয় call `USER_BUSY` পায়। পরীক্ষায় ঠিক তা-ই হয়েছে।

**hash: RAM-এর ছোট খাতা** (restart-এ মুছে যায়):

```xml
<action application="hash" data="insert/last_call/${sip_auth_username}/$1"/>
<action application="log" data="INFO ${hash(select/last_call/${sip_auth_username})}"/>
```

**db: disk-এর খাতা** (থেকে যায়): একই নিয়মে `db` application, `${db(select/...)}`। যেমন "রাতের mode চালু"র switch।

## Practice

1. `7061` বানান: ছুটির দিনে (`date-time`) আলাদা বার্তা, অন্য দিনে 7010।
2. `7062`: সবসময় 1001 বাজবে, ১০ সেকেন্ড পর 1002-ও যোগ হবে, ৩০ সেকেন্ডে voicemail।
3. `*50` চাপলে "রাত mode" চালু-বন্ধ হবে, `db` দিয়ে, আর 7010 সেটা মানবে।

**Checkpoint:** `hangup_after_bridge` না দিলে কী হয়, আর `,` ও `:_:`-এর তফাত, উদাহরণ দিয়ে বলতে পারেন।

---

[⬅ পূর্ববর্তী: Dialplan-এর ভিত্তি](06-dialplan-basics.md) | [Course home](README.md) | [পরবর্তী: Directory ➡](08-directory-users.md)
