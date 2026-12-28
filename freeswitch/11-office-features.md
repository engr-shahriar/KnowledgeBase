# Module 11: Voicemail, transfer, park, pickup

[⬅ পূর্ববর্তী: IVR](10-ivr.md) | [Course home](README.md) | [পরবর্তী: Conference ➡](12-conference.md)

**Level:** Intermediate · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![অফিসের ফোনের ছোট কাজগুলো](images/features.svg)

## 11.1 Voicemail

কেউ না ধরলে:

```xml
<action application="answer"/>
<action application="sleep" data="500"/>
<action application="voicemail" data="default ${domain_name} 1001"/>
```

`default` হলো voicemail profile (`voicemail.conf.xml`), তারপর domain, তারপর mailbox।

| ডায়াল | কাজ |
|---|---|
| `4000` বা `*98` | নিজের voicemail শোনা (PIN: `vm-password`) |
| ভেতরের call, ৩০ সেকেন্ড না ধরলে | Vanilla নিজেই voicemail-এ দেয় |

```bash
fs_cli -x 'voicemail_inject 1001@192.168.1.10 ivr/ivr-hello.wav 1002'
fs_cli -x 'vm_boxcount 1001@192.168.1.10|all'
```

`1:0:0:0` মানে ১টা নতুন, ০টা পুরনো, তারপর জরুরি নতুন ও পুরনো। File থাকে `/var/lib/freeswitch/storage/voicemail/`।

🔴 Vanilla-তে mailbox-এর PIN আর extension **একই** (1001-এর PIN 1001)। প্রত্যেকেরটা বদলান। দুর্বল PIN দিয়ে voicemail-এ ঢুকে মানুষ শুধু শোনে না, কোনো কোনো setup-এ সেখান থেকে বাইরে call-ও করে।

**Email-এ পাঠানো:** user-এ `vm-mailto` ও `vm-attach-file=true` ([Module 08](08-directory-users.md))। Server-এ mail পাঠানোর ব্যবস্থা লাগে:

```bash
apt install -y msmtp msmtp-mta
```

`/etc/msmtprc`-এ আপনার SMTP, আর `switch.conf.xml`-এ `mailer-app` = `sendmail`, `mailer-app-args` = `-t`। Email অংশটা এই course-এ চালিয়ে দেখা হয়নি।

## 11.2 Transfer: তিন রকম

| রকম | মানে | কীভাবে |
|---|---|---|
| **Blind** | সোজা পাঠিয়ে দিলাম | ফোনের Transfer বোতাম, বা কথার মাঝে `*1` তারপর নম্বর |
| **Attended** | আগে নতুন জনকে বললাম "করিম সাহেব line-এ", তারপর | কথার মাঝে `*4` তারপর নম্বর |
| **Server থেকে** | Program দিয়ে | `uuid_transfer` |

```bash
fs_cli -x 'show channels'
fs_cli -x 'uuid_transfer <uuid> 1003 XML default'
fs_cli -x 'uuid_transfer <uuid> -both 7600 XML default'
```

`-both` দিলে দুজনকেই (এখানে meeting-এ)।

কথার মাঝের `*1`, `*2`, `*3`, `*4` আসে vanilla-র `bind_meta_app` থেকে:

```xml
<action application="bind_meta_app" data="1 b s execute_extension::dx XML features"/>
```

`1` কোন বোতাম (`*1`), `b` কে চাপতে পারে (`a`, `b`, `ab`), `s` কোথায় চলবে (একই দিকে), তারপর কাজ।

| কথার মাঝে | Vanilla-তে |
|---|---|
| `*1` | Blind transfer |
| `*2` | Recording শুরু |
| `*3` | তিনজনের কথা |
| `*4` | Attended transfer |

⚠️ ফোনের Transfer বোতাম SIP `REFER` পাঠায়। ২০২৬-এর CVE-2026-116786 এই পথেই। সমাধান ও setting: [Module 24](24-security.md)।

## 11.3 Park: call রেখে অন্য ঘর থেকে তোলা

দোকানে যেমন: "আপনার call ৬০০১-এ রাখা আছে"।

| ডায়াল | কাজ |
|---|---|
| `6000`-এ transfer | Server খালি ঘর খুঁজে নম্বর বলে দেয় |
| `6001` | ঘরে রাখা, বা ঘর থেকে তোলা |
| `5900` / `5901` | সহজ এক ঘরের park / তোলা |

নিজের নিয়ম:

```xml
<action application="valet_park" data="my_lot 71"/>
<action application="valet_park" data="my_lot auto in 71 79"/>
```

```bash
fs_cli -x 'valet_info'
```

কেউ না তুললে কী হবে, সেটা বলতে `valet_parking_timeout` আর `valet_parking_orbit_exten` set করুন, না হলে caller চিরকাল music শোনে।

## 11.4 Pickup ও শোনা

| ডায়াল | কাজ |
|---|---|
| `**1001` | 1001-এর **বাজতে থাকা** call আমি ধরি |
| `*8` | আমার দলের বাজতে থাকা call |
| `870` | শেষ ডায়াল করা নম্বর আবার |
| `*69` | শেষ যে call করেছিল তাকে |
| `88` + 1001 | ⚠️ 1001-এর কথা চুপচাপ শোনা (eavesdrop) |

🔴 **`88` আর `779` vanilla-তে সবার জন্য খোলা!** অফিসে নেওয়ার আগে হয় মুছুন, নয় শুধু supervisor-কে দিন:

```xml
<extension name="supervisor_listen">
  <condition field="${sip_auth_username}" expression="^(1001|1015)$"/>
  <condition field="destination_number" expression="^88(10[01][0-9])$">
    <action application="answer"/>
    <action application="set" data="eavesdrop_enable_dtmf=true"/>
    <action application="eavesdrop" data="${hash(select/${domain_name}-spymap/$1)}"/>
  </condition>
</extension>
```

`eavesdrop_enable_dtmf` চালু থাকলে শোনার সময়: `2` চাপলে agent-কে ফিসফিস (যাকে শুনছেন), `1` অন্যজনকে, `3` দুজনের সাথে, `0` আবার চুপ।

⭐ খেয়াল করুন: `sip_auth_username`, `caller_id_number` নয়। Caller ID ফোনের setting-এ যে কেউ বদলাতে পারে।

মানুষকে জানিয়ে রাখুন যে call শোনা বা record হতে পারে। অনেক জায়গায় এটা আইনের শর্ত।

## 11.5 Group, follow-me, do not disturb

**Follow-me** (desk, ১০ সেকেন্ড পর মোবাইল):

```xml
<action application="bridge" data="{ignore_early_media=true}user/1001@${domain_name}:_:{originate_delay_start=10000,group_confirm_key=1,group_confirm_file=ivr/ivr-accept_reject.wav,group_confirm_cancel_timeout=true}sofia/gateway/provider1/8801711223344"/>
```

মোবাইলে ধরলে `1` চাপতে হয়, না হলে মোবাইলের নিজের voicemail "ধরেছে" হয়ে যেত।

**DND** (`*78` চালু, `*79` বন্ধ):

```xml
<extension name="dnd">
  <condition field="destination_number" expression="^\*7(8|9)$" break="on-false">
    <action application="answer"/>
    <action application="set" data="v=${cond($1 == 8 ? on : off)}"/>
    <action application="db" data="insert/dnd/${sip_auth_username}/${v}"/>
    <action application="playback" data="tone_stream://%(200,100,600);%(200,0,900)"/>
  </condition>
</extension>
```

আর call দেওয়ার আগে দেখা:

```xml
<condition field="${db(select/dnd/1001)}" expression="^on$">
  <action application="voicemail" data="default ${domain_name} 1001"/>
</condition>
```

## Practice

1. 1001 থেকে voicemail রাখুন 1002-তে, `vm_boxcount` দেখুন, 1002 থেকে `4000`-এ শুনুন।
2. একটা call `6001`-এ park করে অন্য ফোন থেকে তুলুন।
3. `88` extension-কে উপরের supervisor সংস্করণ দিয়ে বদলান, অন্য user দিয়ে চেষ্টা করে প্রমাণ করুন আটকায়।

**Checkpoint:** Blind আর attended transfer-এর তফাত, আর কেন `88` vanilla অবস্থায় বিপদ।

---

[⬅ পূর্ববর্তী: IVR](10-ivr.md) | [Course home](README.md) | [পরবর্তী: Conference ➡](12-conference.md)
