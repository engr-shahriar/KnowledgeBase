# Module 26: সমস্যা সমাধানের খাতা: ২৫টা আসল সমস্যা

[⬅ পূর্ববর্তী: Log](25-logs-and-debugging.md) | [Course home](README.md) | [পরবর্তী: Performance ও load test ➡](27-performance-load-test.md)

**Level:** Expert · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![সমস্যা খোঁজার গাছ](images/trouble-tree.svg)

## 26.1 আগে এই চার প্রশ্ন

1. **কী বদলেছে?** বেশির ভাগ সমস্যার উত্তর এখানেই
2. সবার, না একজনের?
3. সবসময়, না মাঝে মাঝে?
4. ভেতরের call, না বাইরের?

তারপর নিচের তালিকা। "একবার restart দিই" সবার শেষে, কারণ তাতে প্রমাণ মুছে যায়।

## 26.2 চালু হয় না, config নেয় না

| # | লক্ষণ | কারণ | সমাধান |
|---|---|---|---|
| ১ | `reloadxml` দিয়েছি, কিছু বদলায়নি | `+OK [[error near line...` | পুরো line পড়ুন, `xmllint` ([Module 03](03-folders-xml-fs-cli.md)) |
| ২ | `Cannot Initialize` | XML ভুল, চালুই হবে না | শেষ বদলানো file; backup |
| ৩ | `+OK [Success]`, তবু extension নেই | File অন্য folder-এ, বা নাম `.xml` নয় | `freeswitch.xml.fsxml`-এ নাম খুঁজুন |
| ৪ | `fs_cli` connect করে না, FreeSWITCH চলছে | `::`-তে শোনে, IPv6 নেই; বা password | `listen-ip=127.0.0.1` |
| ৫ | Profile ওঠে না, `Error Creating SIP UA` | Port অন্যজন নিয়েছে, IP server-এ নেই, বা ভুল pem | `ss -lunp \| grep 5060` |

## 26.3 Login (register)

| # | লক্ষণ | কারণ | সমাধান |
|---|---|---|---|
| ৬ | `SIP auth failure` | Password | নতুন দিন, copy-তে ফাঁকা অক্ষর দেখুন |
| ৭ | `Can't find user` | Domain মেলে না, বা user নেই | `user_exists id 1001 <domain>` |
| ৮ | Log-এ কিছুই নেই | Packet আসে না | `sngrep`; firewall; fail2ban ban করেছে? |
| ৯ | কিছুক্ষণ পর ফোন "offline" | NAT ছিদ্র বন্ধ | `nat-options-ping`, expire ৬০-১২০, TCP |
| ১০ | Browser login ঝুলে থাকে | nginx থেকে plain ws | `https://...:7443` ([Module 22](22-webrtc.md)) |

## 26.4 Call লাগে না

| # | লক্ষণ | কারণ | সমাধান |
|---|---|---|---|
| ১১ | `NO_ROUTE_DESTINATION` | কোনো নিয়ম মেলেনি | `Regex` line; context ঠিক? |
| ১২ | `USER_NOT_REGISTERED` | ওপাশের ফোন বন্ধ | তার registration |
| ১৩ | প্রতি call-এ ১০ সেকেন্ড দেরি | `default_password=1234` | বদলান |
| ১৪ | `INCOMPATIBLE_DESTINATION` / 488 | Codec বা SRTP মেলেনি | দুই SDP পাশাপাশি পড়ুন |
| ১৫ | `Over Session Rate of 30!` | সেকেন্ডে বেশি নতুন call | `sessions-per-second` ([Module 27](27-performance-load-test.md)) |
| ১৬ | দ্বিতীয় ফোনটা বাজে না | কমা দিয়ে bridge | `:_:` ([Module 07](07-dialplan-advanced.md)) |
| ১৭ | কথা শেষে caller voicemail-এ যায় | `hangup_after_bridge` নেই | `true` |
| ১৮ | বাইরের call "সফল" কিন্তু নীরব | Provider early media | siptrace-এ `183` |

## 26.5 শব্দ

| # | লক্ষণ | কারণ | সমাধান |
|---|---|---|---|
| ১৯ | এক দিকে | NAT, `ext-rtp-ip` | [Module 16](16-nat-codec-media.md)-এর ৫ মিনিট |
| ২০ | দুই দিকেই নেই | RTP port বন্ধ | 16384-32768/udp |
| ২১ | ৩০ সেকেন্ডে কাটে | `ACK` পৌঁছায় না | `ext-sip-ip`, Contact, SIP ALG |
| ২২ | ভাঙা ভাঙা | Packet হারায়, বা CPU | MOS; `status`-এ idle CPU |
| ২৩ | প্রতিধ্বনি | ওপাশের speaker | Headset; server-এর সমস্যা প্রায় কখনো নয় |
| ২৪ | শুরুর কথা কাটা | `answer`-এর পরেই বাজানো | `sleep 500` |

## 26.6 Meeting

| # | লক্ষণ | কারণ | সমাধান |
|---|---|---|---|
| ২৫ | PIN দিয়ে ঢুকেই বের হয়ে যায় | `#` মানে hangup | PIN-এর পর `#` নয় ([Module 12](12-conference.md)) |

## 26.7 একটা আসল উদাহরণ, শুরু থেকে শেষ

"**Webphone-এ login হয়, call করলে সাথে সাথে কাটে।**" এই course বানানোর সময়ই ঘটেছে।

1. Log-এ call-এর UUID ধরে শেষ line: `INCOMPATIBLE_DESTINATION`
2. মানে codec বা media মেলেনি। SDP দুটোতেই OPUS আছে, তাহলে codec নয়
3. একটু উপরে: `NO candidate ACL defined, Defaulting to wan.auto` আর `no suitable candidates`
4. মানে browser-এর IP private, আর FreeSWITCH শুধু public মানছে
5. `apply-candidate-acl` তিনটা, profile restart
6. প্রমাণ: call লাগল, `chrome://webrtc-internals`-এ দুই দিকে packet

⭐ শিক্ষা: **শেষের error-টা ফল, কারণ প্রায়ই তার কয়েক line উপরে।**

## 26.8 সাহায্য চাইতে হলে

| দিন | |
|---|---|
| Version | `fs_cli -x version` |
| কী চেয়েছেন, কী হলো | এক এক বাক্যে |
| ওই call-এর log | UUID ধরে, DEBUG |
| SIP trace | এক call-এর |
| কী কী চেষ্টা করেছেন | |

Password, public IP, নম্বর **মুছে** দিন। জায়গা: FreeSWITCH-এর GitHub Discussions ও SignalWire-এর community।

## Practice

বন্ধুকে বলুন আপনার lab-এ চুপিচুপি একটা জিনিস ভাঙতে (উপরের তালিকা থেকে)। ঘড়ি ধরে বের করুন। ১৫ মিনিটের কমে পাঁচবার পারলে আপনি তৈরি।

**Checkpoint:** "শব্দ নেই" শুনে প্রথম তিনটা কাজ কী কী?

---

[⬅ পূর্ববর্তী: Log](25-logs-and-debugging.md) | [Course home](README.md) | [পরবর্তী: Performance ও load test ➡](27-performance-load-test.md)
