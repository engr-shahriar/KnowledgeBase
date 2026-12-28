# Module 16: NAT, codec ও media-র পথ

[⬅ পূর্ববর্তী: CDR](15-cdr-reports.md) | [Course home](README.md) | [পরবর্তী: Lua দিয়ে call চালানো ➡](17-lua.md)

**Level:** Intermediate · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![NAT-এ কেন শব্দ হারায়](images/nat.svg)

## 16.1 NAT-এর সমস্যা

বাসার router-এর ভেতরে আপনার ফোনের IP `192.168.0.5`, বাইরের দুনিয়া দেখে router-এর IP `203.0.113.7`।

ফোন SDP-তে লেখে: "কণ্ঠ পাঠাও **192.168.0.5**-এ।" বাইরের server সেখানে পাঠাতে পারে না। ফল: call লাগে, শব্দ নেই।

চিঠিতে ফেরত ঠিকানা লিখলেন "আমার ঘর, দোতলা", শহরের নাম দিলেন না। ডাকঘর ফেরত পাঠাবে কোথায়?

## 16.2 FreeSWITCH নিজে NAT-এর পেছনে

Cloud server (AWS, GCP) বা অফিসের router-এর ভেতরে FreeSWITCH থাকলে, **দুই profile-এ**:

```xml
<param name="ext-sip-ip" value="203.0.113.10"/>
<param name="ext-rtp-ip" value="203.0.113.10"/>
```

অথবা এক জায়গায়, `vars.xml`:

```xml
<X-PRE-PROCESS cmd="set" data="external_sip_ip=203.0.113.10"/>
<X-PRE-PROCESS cmd="set" data="external_rtp_ip=203.0.113.10"/>
```

⭐ তারপর router-এ port forward: `5060/udp`, `5080/udp`, `16384-32768/udp`। (কম call হলে range ছোট করুন, `switch.conf.xml`-এ `rtp-start-port`, `rtp-end-port`।)

`local-network-acl` (`localnet.auto`) FreeSWITCH-কে বলে কারা ভেতরের: তাদের private IP দেয়, বাকিদের public। VPN-এর network আলাদা হলে সেটাও এই তালিকায় চাই।

IP বদলায় এমন সংযোগে: `value="stun:stun.freeswitch.org"` বা `value="host:my.ddns.net"`।

⚠️ Cloud-এ `ext-rtp-ip` ভুললে সবচেয়ে চেনা লক্ষণ: **ভেতরে সব ঠিক, বাইরের call-এ এক দিকে শব্দ।**

## 16.3 ফোন NAT-এর পেছনে

বেশির ভাগ সময় FreeSWITCH নিজেই সামলায়:

- `apply-nat-acl` = `nat.auto`: Contact-এ private IP কিন্তু packet public থেকে এলে সেটা মনে রাখে (`fs_nat=yes`)
- **RTP auto-adjust**: SDP-তে যা-ই লেখা থাক, যেখান থেকে কণ্ঠ আসছে সেখানেই ফেরত পাঠায়

🔴 Auto-adjust সুবিধার, কিন্তু চোরের জন্যও: কেউ আগে packet পাঠিয়ে কণ্ঠ নিজের দিকে টানতে পারে (CVE-2026-119293)। [Module 24](24-security.md)-এর দুই variable এটা সামলায়, `install.sh` বসিয়ে দেয়।

Login হয়, কিন্তু কিছুক্ষণ পরে call আসে না? Router ছিদ্রটা বন্ধ করে দিয়েছে। খোলা রাখতে `internal.xml`-এ:

```xml
<param name="nat-options-ping" value="true"/>
```

আর ফোনে registration expire ৬০-১২০ সেকেন্ড, অথবা ⭐ TCP/TLS ব্যবহার।

Router-এ **SIP ALG** থাকলে বন্ধ করুন। "সাহায্য" করতে গিয়ে SIP message ভাঙে।

## 16.4 Codec

| Codec | Bitrate (তারে মোটামুটি) | মান | কোথায় |
|---|---|---|---|
| **PCMA** (G.711a) | 87 kbps | সাধারণ ফোন | বাংলাদেশ, ইউরোপের provider |
| **PCMU** (G.711u) | 87 kbps | সাধারণ | আমেরিকা |
| **G722** | 87 kbps | HD | অফিসের desk phone |
| **OPUS** | 20-60 kbps | ⭐ সেরা, packet হারালেও টেকে | Browser, mobile |
| **G729** | 31 kbps | ঠিকঠাক | পুরনো, কম bandwidth-এর trunk |

```xml
<X-PRE-PROCESS cmd="set" data="global_codec_prefs=OPUS,G722,PCMA,PCMU"/>
<X-PRE-PROCESS cmd="set" data="outbound_codec_prefs=PCMA,PCMU"/>
```

G729: FreeSWITCH-এর সাথে আসা module শুধু **pass-through**, মানে দুই পাশই G729 হলে চলে, কিন্তু IVR বাজাতে বা অন্য codec-এ বদলাতে পারে না।

**Transcoding** মানে এক codec থেকে আরেকটায় বদল। CPU খায়, মান কমে। এড়ানোর উপায়: দুই দিকে একই codec বাছা:

```xml
<action application="bridge" data="{absolute_codec_string='PCMA,PCMU'}sofia/gateway/provider1/88$1"/>
```

`inherit_codec=true` দিলে B যা বেছেছে, A-কেও সেটাই দেয়।

চলমান call-এ কে কোন codec: `show channels`-এর `read_codec` আর `write_codec`।

## 16.5 কণ্ঠ কোন পথে যাবে: তিন mode

![তিন media mode](images/media-modes.svg)

| Mode | কীভাবে | CPU | হারান |
|---|---|---|---|
| **Default** | FreeSWITCH মাঝে, সব বোঝে | সবচেয়ে বেশি | কিছু না |
| **Proxy media** `proxy_media=true` | মাঝে, কিন্তু খোলে না | কম | Recording, IVR, codec বদল |
| **Bypass media** `bypass_media=true` | কণ্ঠ সরাসরি দুই ফোনে | প্রায় শূন্য | উপরের সব, আর NAT-এ প্রায়ই ভাঙে |

```xml
<action application="set" data="bypass_media=true"/>
<action application="bridge" data="user/1002@${domain_name}"/>
```

চলার মাঝেও: `fs_cli -x 'uuid_media off <uuid>'`।

⭐ সন্দেহ হলে **default** রাখুন। একটা ছোট server-ই শত call টানে ([Module 27](27-performance-load-test.md))। Bypass তখনই, যখন মেপে দেখেছেন দরকার।

## 16.6 শব্দ নেই: ৫ মিনিটের পথ

1. `7001` (echo) ডায়াল করুন। নিজেকে শুনলে ফোন আর server-এর মাঝে সব ঠিক, সমস্যা অন্য পাশে
2. siptrace-এ SDP-র `c=` line: দুই দিকের IP কি **পৌঁছানো যায়** এমন?
3. Packet আসছে? `tcpdump -ni any udp portrange 16384-32768 -c 20`

| tcpdump-এ | মানে |
|---|---|
| কিছুই নেই | Firewall, port forward |
| শুধু আসছে | FreeSWITCH-এর পাঠানোর ঠিকানা ভুল (`ext-rtp-ip`), বা বের হওয়া আটকানো |
| শুধু যাচ্ছে | ফোনের দিকের NAT/firewall |
| দুই দিকেই | Codec, SRTP, বা ফোনের mic/speaker |

৩০ সেকেন্ডে কেটে যায় ঠিক ঠিক? `ACK` হারাচ্ছে: Contact/`ext-sip-ip` ভুল। ৫ মিনিটে (৩০০ সেকেন্ড)? `rtp-timeout-sec`, মানে কণ্ঠ আসছেই না।

## Practice

1. `global_codec_prefs` বদলে শুধু `PCMA` করুন, profile restart, siptrace-এ SDP-তে কী বদলাল দেখুন।
2. দুই LAN ফোনে `bypass_media=true` দিয়ে call করে `tcpdump`-এ প্রমাণ করুন server দিয়ে RTP যাচ্ছে না।

**Checkpoint:** ৩০ সেকেন্ডে কাটা আর ৩০০ সেকেন্ডে কাটা, দুটোর কারণ আলাদা করে বলতে পারেন।

---

[⬅ পূর্ববর্তী: CDR](15-cdr-reports.md) | [Course home](README.md) | [পরবর্তী: Lua দিয়ে call চালানো ➡](17-lua.md)
