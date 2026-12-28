# Module 10: IVR: "Sales-এর জন্য ১ চাপুন"

[⬅ পূর্ববর্তী: Gateway](09-gateways-trunks.md) | [Course home](README.md) | [পরবর্তী: Voicemail ➡](11-office-features.md)

**Level:** Intermediate · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![IVR-এর গাছ](images/ivr.svg)

## 10.1 Menu লেখা

`/etc/freeswitch/ivr_menus/lab_ivr.xml`:

```xml
<menu name="lab_main"
      greet-long="phrase:lab_menu"
      greet-short="phrase:lab_menu"
      invalid-sound="ivr/ivr-that_was_an_invalid_entry.wav"
      exit-sound="voicemail/vm-goodbye.wav"
      timeout="5000" inter-digit-timeout="2000"
      max-failures="3" max-timeouts="2" digit-len="4">
  <entry action="menu-exec-app" digits="1" param="transfer 7021 XML default"/>
  <entry action="menu-exec-app" digits="2" param="transfer 7200 XML default"/>
  <entry action="menu-sub"      digits="3" param="lab_info"/>
  <entry action="menu-exec-app" digits="0" param="transfer 1001 XML default"/>
  <entry action="menu-exec-app" digits="/^(10[01][0-9])$/" param="transfer $1 XML default"/>
  <entry action="menu-top"      digits="9"/>
</menu>
```

| Setting | মানে |
|---|---|
| `greet-long` | প্রথমবার যা শোনাবে |
| `greet-short` | ভুল করলে বা চুপ থাকলে দ্বিতীয়বার |
| `timeout` | শোনানো শেষে কত ms অপেক্ষা |
| ⭐ `inter-digit-timeout` | দুই চাপের মাঝে কতক্ষণ। `1` চেপে মানুষ থামল, নাকি `1002` লিখছে, এটা দিয়ে বোঝে |
| `max-failures` | কতবার ভুল |
| `max-timeouts` | কতবার চুপ |
| `digit-len` | সর্বোচ্চ কত অঙ্ক |

| Action | মানে |
|---|---|
| `menu-exec-app` | একটা application চালাও |
| `menu-sub` | ভেতরের আরেক menu |
| `menu-top` | প্রথম menu-তে ফেরো |
| `menu-back` | আগের menu |
| `menu-exit` | বের হও |

`digits="/.../"` slash-এর ভেতরে regex, তাই caller সরাসরি 1002-ও চাপতে পারে।

Dialplan থেকে ডাকা:

```xml
<action application="answer"/>
<action application="sleep" data="500"/>
<action application="ivr" data="lab_main"/>
```

⚠️ `answer` আগে, না হলে অনেক network-এ বোতাম কাজ করে না।

## 10.2 নিজের কণ্ঠ বসানো

মোবাইলে record করুন, server-এ আনুন, তারপর ঠিক format-এ:

```bash
apt install -y ffmpeg
ffmpeg -i menu.m4a -ac 1 -ar 8000 -c:a pcm_s16le /usr/share/freeswitch/sounds/bn/menu.wav
```

| অংশ | মানে |
|---|---|
| `-ac 1` | এক channel (mono) |
| `-ar 8000` | ফোনের মান। HD call বেশি হলে 16000-এর আরেকটা |
| `pcm_s16le` | WAV-এর সাধারণ ভেতর |

তারপর `greet-long="/usr/share/freeswitch/sounds/bn/menu.wav"`।

অথবা ফোন থেকেই record, `7055` বানিয়ে:

```xml
<action application="answer"/>
<action application="playback" data="tone_stream://%(500,0,800)"/>
<action application="record" data="/usr/share/freeswitch/sounds/bn/menu.wav 60 200 3"/>
<action application="playback" data="/usr/share/freeswitch/sounds/bn/menu.wav"/>
```

`60` সর্বোচ্চ সেকেন্ড, `200` এর কম জোর হলে নীরবতা, `3` সেকেন্ড চুপ থাকলে শেষ।

## 10.3 Phrase: টুকরো জোড়া দিয়ে বাক্য

`phrase:lab_menu` হলো কয়েকটা ছোট file পরপর। `/etc/freeswitch/lang/en/ivr/lab.xml`:

```xml
<macro name="lab_menu" pause="100">
  <input pattern="(.*)">
    <match>
      <action function="play-file" data="ivr/ivr-sales.wav"/>
      <action function="play-file" data="voicemail/vm-press.wav"/>
      <action function="play-file" data="digits/1.wav"/>
    </match>
  </input>
</macro>
```

"Sales, press, one।" কণ্ঠ বদলালে এক জায়গায় বদলালেই সব menu বদলায়।

## 10.4 সংখ্যা ও তথ্য চাওয়া: `play_and_get_digits`

Menu নয়, একটা **মান** চাইলে (order নম্বর, PIN):

```xml
<action application="play_and_get_digits"
        data="4 6 3 5000 # ivr/ivr-please_enter_pin_followed_by_pound.wav ivr/ivr-that_was_an_invalid_entry.wav order_id \d{4,6} 2000"/>
<action application="log" data="NOTICE order: ${order_id}"/>
```

ক্রম: কম অঙ্ক, বেশি অঙ্ক, কয়বার, কত ms অপেক্ষা, শেষের বোতাম, প্রশ্নের শব্দ, ভুলের শব্দ, **কোন variable-এ**, regex, অঙ্কের মাঝের সময়।

Order নম্বর database-এ খোঁজা: [Module 17](17-lua.md) (Lua) বা [Module 19](19-event-socket-outbound-dialer.md) (Python)।

## 10.5 ভালো IVR-এর নিয়ম

| করুন | করবেন না |
|---|---|
| ৪টার বেশি পছন্দ নয় | ৯টা পছন্দ, মাঝে ভুলে যায় |
| আগে কাজ, পরে নম্বর: "Sales-এর জন্য **১**" | "১ চাপুন Sales..." |
| ⭐ `0` = মানুষ, সবসময় | গোলকধাঁধা |
| ৩ বার ভুলে মানুষের কাছে | ৩ বার ভুলে কেটে দেওয়া |
| শুভেচ্ছা ৫ সেকেন্ডের কম | এক মিনিটের বিজ্ঞাপন |

৩ বার ভুলের পরে মানুষের কাছে পাঠাতে `ivr` line-এর **পরে** লিখুন:

```xml
<action application="ivr" data="lab_main"/>
<action application="transfer" data="1001 XML default"/>
```

## 10.6 বোতাম কাজ করে না?

| কারণ | কীভাবে বুঝবেন | সমাধান |
|---|---|---|
| DTMF অন্য পদ্ধতিতে আসে | `/log 7`-এ `RTP RECV DTMF` line নেই | ফোনে **RFC2833 / RFC4733** বাছুন |
| Provider কণ্ঠের ভেতরে পাঠায় (inband) | কানে টুঁ শোনা যায়, log-এ নেই | `<action application="start_dtmf"/>` |
| ফোন SIP INFO পাঠায় | siptrace-এ `INFO` | Profile-এ `dtmf-type` = `info` |
| `answer` নেই | Call "ringing"-ই থাকে | আগে `answer` |

## Practice

1. নিজের কণ্ঠে বাংলা menu বানান: ১ Sales, ২ Support, ০ মানুষ।
2. `3`-এ একটা sub-menu: "ঠিকানা শুনতে ১, সময় জানতে ২"।
3. ইচ্ছা করে চুপ থাকুন আর ভুল চাপুন, log-এ কী আসে দেখুন।

**Checkpoint:** `1002` চাপলে সোজা 1002, আর `1` চেপে ২ সেকেন্ড থামলে Sales।

---

[⬅ পূর্ববর্তী: Gateway](09-gateways-trunks.md) | [Course home](README.md) | [পরবর্তী: Voicemail ➡](11-office-features.md)
