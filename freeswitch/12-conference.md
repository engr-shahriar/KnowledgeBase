# Module 12: Conference: অনেকজনের meeting

[⬅ পূর্ববর্তী: Voicemail](11-office-features.md) | [Course home](README.md) | [পরবর্তী: Call center ➡](13-call-center.md)

**Level:** Intermediate · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Conference-এর ভেতরটা](images/conference.svg)

## 12.1 সবচেয়ে সহজ

```xml
<action application="answer"/>
<action application="conference" data="lab7600@wideband+4321"/>
```

| অংশ | মানে |
|---|---|
| `lab7600` | ঘরের নাম, যা খুশি। প্রথমজন ঢুকলে তৈরি, শেষজন গেলে শেষ |
| `@wideband` | কোন **profile** (নিয়মের সেট), `conference.conf.xml`-এ |
| `+4321` | PIN |

Vanilla-র তৈরি ঘর:

| নম্বর | শব্দের মান |
|---|---|
| `30xx` | 8 kHz, সাধারণ ফোন |
| `31xx` | 16 kHz, HD |
| `33xx` | 48 kHz, Opus/browser |
| `35xx` | Video (canvas, সবাই এক পর্দায়) |

FreeSWITCH মাঝে বসে সবার কণ্ঠ **mix** করে, প্রত্যেককে "নিজেরটা বাদে সবার" কণ্ঠ পাঠায়। তাই একটু CPU লাগে।

⚠️ **ছোট কিন্তু বিরক্তিকর ফাঁদ:** PIN দিয়ে `#` চাপবেন না। PIN চার অঙ্ক হলেই ঢুকিয়ে দেয়, আর তারপরের `#` meeting-এর ভেতরে গিয়ে পড়ে, যেখানে `#` মানে **বের হও**। পরীক্ষায় `4321#` চেপে সত্যিই ঢুকেই বেরিয়ে গেছি। হয় মানুষকে বলুন, নয় নিচের caller-controls থেকে `#` সরান।

## 12.2 বোতাম (caller-controls)

| চাপুন | Vanilla default |
|---|---|
| `0` | নিজেকে mute |
| `*` | নিজেকে deaf-mute |
| `9` `8` `7` | Energy (শব্দের সীমা) বেশি, ঠিক, কম |
| `6` `5` `4` | শোনার আওয়াজ বেশি, ঠিক, কম |
| `3` `2` `1` | বলার আওয়াজ বেশি, ঠিক, কম |
| `#` | বের হওয়া |

নিজের সেট, `conference.conf.xml`-এর `<caller-controls>`-এর ভেতরে:

```xml
<group name="simple">
  <control action="mute" digits="*6"/>
  <control action="vol listen up" digits="*2"/>
  <control action="vol listen dn" digits="*8"/>
</group>
```

আর profile-এ `<param name="caller-controls" value="simple"/>`।

## 12.3 Moderator আর শ্রোতা

```xml
<action application="conference" data="townhall@wideband+flags{moderator}"/>
<action application="conference" data="townhall@wideband+flags{mute}"/>
<action application="conference" data="townhall@wideband+flags{join-only}"/>
```

| Flag | মানে |
|---|---|
| `moderator` | নেতা |
| `mute` | চুপ করে ঢোকে |
| `deaf` | শোনে না |
| `join-only` | Meeting চলছে থাকলে তবেই ঢোকে, নিজে শুরু করতে পারে না |
| `endconf` | ⭐ ইনি বের হলে সবার meeting শেষ |
| `nomoh` | একা থাকলে music নেই |
| `mintwo` | একজন বাকি থাকলে শেষ |

Profile-এ `wait-mod` flag (`conference-flags`) দিলে moderator আসা পর্যন্ত সবাই music শোনে।

এক নম্বরে দুই PIN:

```xml
<param name="pin" value="1111"/>
<param name="moderator-pin" value="9999"/>
```

## 12.4 বাইরে থেকে চালানো

```bash
fs_cli -x 'conference list'
fs_cli -x 'conference lab7600 list'
fs_cli -x 'conference lab7600 mute all'
fs_cli -x 'conference lab7600 kick 3'
fs_cli -x 'conference lab7600 play ivr/ivr-hello.wav'
fs_cli -x 'conference lab7600 record /tmp/meet.wav'
fs_cli -x 'conference lab7600 bgdial user/1002'
```

`list`-এর প্রতি line-এর শুরুর সংখ্যা **member id**, `kick 3`-এর 3 সেটা। `bgdial` কাউকে ফোন দিয়ে ঢোকায়।

`mute all` শুধু শ্রোতাদের, moderator-রা বাদ যান।

## 12.5 বড় meeting: কোথায় আটকায়

| সমস্যা | কারণ | সমাধান |
|---|---|---|
| শোরগোল | সবার mic খোলা | শ্রোতাদের `mute`, `energy-level` 200-300 |
| প্রতিধ্বনি | কারও speaker-এর শব্দ mic-এ | তাকে mute বা headphone। একে একে mute করে খুঁজুন |
| CPU বেশি | সবাই আলাদা codec | সবাইকে এক codec, শ্রোতাদের জন্য কম rate |
| Codec-এ মান কম | `rate` 8000 | `@wideband` বা `@ultrawideband` |
| Video ভারী | Canvas mix প্রতি frame-এ | আলাদা server; ৩-৪ জনের বেশি হলে মাপুন |

Verto (FreeSWITCH-এর নিজের JSON দিয়ে browser meeting) আর video এই course-এ শুধু পরিচয়, পরীক্ষা করা হয়নি।

## Practice

1. তিনজন মিলে `7600`-এ ঢুকুন, fs_cli থেকে একজনকে mute, একজনকে kick।
2. `7601` বানান: 1001 moderator (`endconf` সহ), বাকি সবাই mute। Condition-এ `sip_auth_username` ব্যবহার করুন।

**Checkpoint:** `#` ফাঁদ ব্যাখ্যা করতে পারেন, আর `conference list` পড়ে member id খুঁজে পান।

---

[⬅ পূর্ববর্তী: Voicemail](11-office-features.md) | [Course home](README.md) | [পরবর্তী: Call center ➡](13-call-center.md)
