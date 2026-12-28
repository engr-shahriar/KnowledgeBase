# Module 09: Gateway: provider-এর সাথে বাইরের call

[⬅ পূর্ববর্তী: Directory](08-directory-users.md) | [Course home](README.md) | [পরবর্তী: IVR ➡](10-ivr.md)

**Level:** Intermediate · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Trunk-এর দুই দিক](images/gateway.svg)

## 9.1 Provider থেকে যা চেয়ে নেবেন

| তথ্য | উদাহরণ |
|---|---|
| SIP server | `sip1.provider.example` |
| Login-এর ধরন | Username/password, নাকি শুধু আপনার IP চিনবে |
| নম্বর পাঠানোর format | `8801...`, `+8801...`, নাকি `01...` |
| আপনার DID কী format-এ আসবে | `09610000001`, `8809610000001` |
| RTP-র IP range | Firewall-এর জন্য |
| কত channel, কত CPS | একসাথে কত call |
| Codec | সাধারণত PCMA/PCMU |

বাংলাদেশে নিজের অফিসের জন্য licensed IP telephony (IPTSP) provider থেকে `096...` নম্বর নিন। নিয়ম বদলায়, তাই নতুন ব্যবসার আগে BTRC-র website-এ বর্তমান license-এর শর্ত দেখুন।

## 9.2 Register করা gateway

`/etc/freeswitch/sip_profiles/external/provider1.xml`:

```xml
<include>
  <gateway name="provider1">
    <param name="proxy" value="sip1.provider.example"/>
    <param name="username" value="CHANGE_ME"/>
    <param name="password" value="CHANGE_ME"/>
    <param name="register" value="true"/>
    <param name="expire-seconds" value="600"/>
    <param name="retry-seconds" value="30"/>
    <param name="caller-id-in-from" value="true"/>
    <param name="ping" value="30"/>
    <param name="extension" value="09610000001"/>
    <param name="context" value="public"/>
  </gateway>
</include>
```

| param | মানে |
|---|---|
| `register` | "আমি এখানে আছি" বলে login। IP দিয়ে চেনে এমন provider-এ `false` |
| ⭐ `caller-id-in-from` | আপনার নম্বর `From`-এ দাও। না দিলে username যায়, অনেক provider তখন caller ID ভুল দেখায় |
| `ping` | প্রতি ৩০ সেকেন্ডে "বেঁচে আছ?" (`OPTIONS`)। উত্তর না এলে gateway DOWN |
| `retry-seconds` | Login ব্যর্থ হলে কতক্ষণ পরে আবার |
| `extension` | Provider DID না পাঠালে এই নম্বর ধরে নাও |

```bash
chown freeswitch:freeswitch /etc/freeswitch/sip_profiles/external/provider1.xml
chmod 640 /etc/freeswitch/sip_profiles/external/provider1.xml
fs_cli -x 'sofia profile external rescan'
fs_cli -x 'sofia status gateway provider1'
```

| State | মানে |
|---|---|
| ⭐ `REGED` | হয়েছে |
| `NOREG` | Register চাওয়াই হয়নি (`register=false`), সমস্যা নয় |
| `TRYING` | চেষ্টা চলছে |
| `FAIL_WAIT` | ব্যর্থ, একটু পরে আবার। Log-এ code দেখুন |

`rescan` শুধু **নতুন** gateway আনে। বদলানো হলে আগে মারুন:

```bash
fs_cli -x 'sofia profile external killgw provider1'
fs_cli -x 'sofia profile external rescan'
```

Vanilla-র `example.com` gateway `NOREG` দেখাবে, ওটা নমুনা। মুছে দিতে পারেন।

## 9.3 বাইরে call (outbound)

```xml
<extension name="lab_outbound_bd">
  <condition field="${toll_allow}" expression="domestic"/>
  <condition field="destination_number" expression="^(?:\+?88)?(01[3-9]\d{8})$">
    <action application="limit" data="hash outbound ${sip_auth_username} 2 !USER_BUSY"/>
    <action application="set" data="effective_caller_id_number=09610000001"/>
    <action application="set" data="hangup_after_bridge=true"/>
    <action application="set" data="continue_on_fail=NETWORK_OUT_OF_ORDER,NORMAL_TEMPORARY_FAILURE,GATEWAY_DOWN,RECOVERY_ON_TIMER_EXPIRE,NO_ROUTE_DESTINATION"/>
    <action application="bridge" data="{progress_timeout=6}sofia/gateway/provider1/88$1|sofia/gateway/provider2/88$1"/>
    <action application="answer"/>
    <action application="playback" data="ivr/ivr-call_cannot_be_completed_as_dialed.wav"/>
    <action application="hangup" data="${originate_disposition}"/>
  </condition>
</extension>
```

প্রতি line-এর কারণ:

1. অনুমতি (`toll_allow`) না থাকলে এই নিয়ম মেলেই না
2. নম্বর যেভাবেই লিখুক, `88` ঠিক করে পাঠানো হয়
3. একজনের একসাথে সর্বোচ্চ ২টা call
4. Provider যে নম্বর আপনাকে দিয়েছে শুধু সেটাই caller ID। অন্যের নম্বর বসানো বেআইনি, আর provider আটকায়
5. provider1 চুপ বা অসুস্থ হলে provider2। ⭐ `continue_on_fail`-এ `USER_BUSY` **নেই**, কারণ মানুষ ব্যস্ত হলে অন্য পথেও ব্যস্ত
6. `progress_timeout=6`: ৬ সেকেন্ডে রিং-এর খবর না এলে ওই provider ছেড়ে দাও

আমাদের পরীক্ষায়: provider1 বন্ধ করলে call নিজে থেকেই provider2 দিয়ে গেছে, আর তৃতীয় একসাথের call `USER_BUSY` পেয়েছে।

🔴 **আন্তর্জাতিক নিয়ম দরকার না হলে লিখবেনই না।** Toll fraud-এর টাকা প্রায় সবসময় বিদেশি দামি নম্বরে যায়। দরকার হলে শুধু যে যে দেশ লাগে, তাদের code আলাদা করে লিখুন, provider-এর কাছেও বাকি বন্ধ করান।

## 9.4 ভেতরে call (inbound)

বাইরের call আসে `external` profile-এ, `public` context-এ:

```xml
<include>
  <extension name="lab_did_main">
    <condition field="destination_number" expression="^\+?(?:88)?(09610000001)$">
      <action application="set" data="domain_name=$${domain}"/>
      <action application="transfer" data="7010 XML default"/>
    </condition>
  </extension>
</include>
```

⭐ `public`-এর কাজ একটাই: **চেনা DID** ধরে ভেতরের ঠিক জায়গায় পাঠানো। বাকি সব নিজে থেকেই ব্যর্থ হয়।

DID কোন format-এ আসছে জানেন না? Log-এ `Processing ... in context public` line-এ `->`-এর পরের অংশ দেখুন।

## 9.5 IP দিয়ে চেনা provider: ACL

Provider password না দিলে তার IP চিনে নিন, আর বাকিদের আটকান। `autoload_configs/acl.conf.xml`-এ:

```xml
<list name="providers" default="deny">
  <node type="allow" cidr="203.0.113.10/32"/>
  <node type="allow" cidr="203.0.113.11/32"/>
</list>
```

`sip_profiles/external.xml`-এ:

```xml
<param name="apply-inbound-acl" value="providers"/>
```

```bash
fs_cli -x reloadacl
fs_cli -x 'sofia profile external restart'
fs_cli -x 'acl 203.0.113.10 providers'
```

শেষ command `true` দেখাবে। Firewall-এও 5080 শুধু ওই IP-দের জন্য খুলুন। দুই তালা একটার চেয়ে ভালো।

## 9.6 Provider call নিচ্ছে না

| Code / cause | মানে | কী করবেন |
|---|---|---|
| 401/407 বারবার | Password ভুল | Username, password, `realm` |
| 403 | নিষেধ | Balance, caller ID format, IP তালিকা |
| 404 | নম্বর চেনে না | `88`, `+` format |
| 488 | Codec মেলেনি | `outbound_codec_prefs` ([Module 16](16-nat-codec-media.md)) |
| 503 | তাদের line ব্যস্ত বা CPS বেশি | Channel সংখ্যা জিজ্ঞেস করুন |
| `RECOVERY_ON_TIMER_EXPIRE` | কেউ উত্তরই দেয়নি | IP, port, firewall |

Provider-কে লিখলে সবসময় দিন: **সময়, দুই নম্বর, আর SIP Call-ID** (`${sip_call_id}`)।

## Practice

1. আরেকটা VM-এ FreeSWITCH বসিয়ে সেটাকে "নকল provider" বানান: সেখানে `provider1` নামের একটা user, আর 8801... নম্বরে `&echo`। এবার নিজের gateway দিয়ে call করুন। এই course-এর সব trunk পরীক্ষা ঠিক এভাবেই হয়েছে।
2. নকল provider বন্ধ করে দেখুন কত সেকেন্ডে দ্বিতীয়টায় যায়।

**Checkpoint:** `public` context-এ outbound নিয়ম রাখলে কী বিপদ, এক বাক্যে।

---

[⬅ পূর্ববর্তী: Directory](08-directory-users.md) | [Course home](README.md) | [পরবর্তী: IVR ➡](10-ivr.md)
