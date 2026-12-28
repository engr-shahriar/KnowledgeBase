# Module 04: প্রথম call: দুই ফোন জোড়া

[⬅ পূর্ববর্তী: Folder](03-folders-xml-fs-cli.md) | [Course home](README.md) | [পরবর্তী: SIP ➡](05-sip-rtp-sofia.md)

**Level:** Beginner · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![দুই ফোনের প্রথম call](images/first-call.svg)

## 4.1 তৈরি user আছেই

Vanilla config-এ 1000 থেকে 1019 পর্যন্ত ২০টা user তৈরি। একটা দেখুন, `/etc/freeswitch/directory/default/1001.xml`:

```xml
<include>
  <user id="1001">
    <params>
      <param name="password" value="$${default_password}"/>
      <param name="vm-password" value="1001"/>
    </params>
    <variables>
      <variable name="toll_allow" value="domestic,international,local"/>
      <variable name="user_context" value="default"/>
      <variable name="effective_caller_id_name" value="Extension 1001"/>
      <variable name="effective_caller_id_number" value="1001"/>
    </variables>
  </user>
</include>
```

| Line | মানে |
|---|---|
| `password` | SIP login-এর password (`vars.xml` থেকে) |
| `vm-password` | Voicemail শোনার PIN |
| `toll_allow` | কোন ধরনের নম্বরে call করতে পারবে |
| ⭐ `user_context` | Login করা এই user-এর call dialplan-এর কোন ঘরে যাবে |
| `effective_caller_id_*` | অন্যের ফোনে কী নাম ও নম্বর দেখাবে |

## 4.2 Softphone বসানো

| ঘর | মান |
|---|---|
| Username | `1001` (অন্য ফোনে `1002`) |
| Domain / SIP server | `192.168.1.10` (আপনার server-এর IP) |
| Password | `/root/freeswitch-lab.txt`-এর `SIP_PASS` |
| Transport | UDP |

⚠️ Domain-এ **IP-ই** দিন। Vanilla-র domain হলো server-এর IP, নাম দিলে `Can't find user` আসতে পারে।

## 4.3 Login হয়েছে?

```bash
fs_cli -x 'show registrations'
```

```
reg_user,realm,token,url,expires,network_ip,network_port,...
1002,192.168.1.10,3b0279ad-...,sofia/internal/sip:1002@192.168.1.21:5062,...
1001,192.168.1.10,4c4630ea-...,sofia/internal/sip:1001@192.168.1.20:5060,...

2 total.
```

## 4.4 Call করুন

| 1001 থেকে ডায়াল | যা হবে |
|---|---|
| `7000` | "Hello" শুনে কেটে যাবে |
| `7001` | ⭐ নিজের কথা নিজে শুনবেন (echo)। **কণ্ঠ দুই দিকে যাচ্ছে তার সেরা প্রমাণ** |
| `1002` | অন্য ফোন বাজবে, ধরুন, কথা বলুন |
| `9664` | Hold music |

কথা চলার সময় server-এ:

```bash
fs_cli -x 'show calls'
fs_cli -x 'show channels count'
```

এক call, কিন্তু `show channels`-এ **দুই** line। A-leg আর B-leg, [Module 01](01-what-is-freeswitch.md)-এর কথা।

## 4.5 Server থেকে call শুরু করা: `originate`

⭐ FreeSWITCH-এর সবচেয়ে মজার command:

```bash
fs_cli -x 'originate user/1002 &echo'
fs_cli -x 'originate user/1001 1002 XML default'
```

| অংশ | মানে |
|---|---|
| `user/1002` | আগে এঁকে call করো |
| `&echo` | ধরলে এই application চালাও |
| `1002 XML default` | ধরলে dialplan-এর `default` ঘরে 1002-তে পাঠাও, মানে দুই ফোন জোড়া |

উত্তর `+OK <uuid>` মানে ধরেছে। ব্যর্থ হলে কারণ:

| উত্তর | মানে |
|---|---|
| `-ERR USER_NOT_REGISTERED` | User আছে, ফোন login করা নেই |
| `-ERR SUBSCRIBER_ABSENT` | ওই নামে user-ই নেই |
| `-ERR NO_ANSWER` | বেজেছে, ধরেনি |
| `-ERR USER_BUSY` | ব্যস্ত |

Click-to-call, dialer, AI outbound call, সব এই এক command-এর উপরে।

## 4.6 না হলে

| লক্ষণ | দেখুন |
|---|---|
| Login হয় না | Password ঠিক? `fs_cli`-তে `/log 7` দিয়ে চেষ্টা করুন: `SIP auth failure` মানে password ভুল |
| Log-এ কিছুই আসে না | Packet পৌঁছায় না: IP, firewall, VM Bridged কি না |
| `Can't find user [1001@অন্য-domain]` | ফোনে domain ভুল |
| প্রতি call-এ ১০ সেকেন্ড দেরি | `default_password` এখনো `1234` |
| Call লাগে, শব্দ নেই | RTP port 16384-32768/udp বন্ধ |

## Practice

1. দুই ফোনে call করে `show channels`-এর দুই UUID খুঁজুন। একটায় `uuid_kill` দিন। অন্যটার কী হলো?
2. `directory/default/1001.xml` copy করে `2050.xml` বানান, ভেতরে সব `1001` বদলে `2050`। `reloadxml` দিয়ে ওই নামে login করুন। তারপর 1001 থেকে `2050` ডায়াল করুন। লাগে না কেন? (উত্তর [Module 06](06-dialplan-basics.md)-এ: dialplan শুধু `10[01][0-9]` চেনে।)

**Checkpoint:** `7001`-এ নিজের কণ্ঠ শুনেছেন, আর দুই ফোনে কথা হয়েছে।

---

[⬅ পূর্ববর্তী: Folder](03-folders-xml-fs-cli.md) | [Course home](README.md) | [পরবর্তী: SIP ➡](05-sip-rtp-sofia.md)
