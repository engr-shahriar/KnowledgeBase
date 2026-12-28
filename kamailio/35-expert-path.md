# Module 35: Expert হওয়ার পথ: practice, interview, কাজ

[⬅ পূর্ববর্তী: Cheatsheet](34-cheatsheet.md) | [Course home](README.md)

**Level:** Expert · **সময়:** চলতে থাকবে

---

## 35.1 ১২ সপ্তাহের পরিকল্পনা

![১২ সপ্তাহ](images/plan.svg)

| সপ্তাহ | Module | প্রমাণ |
|---|---|---|
| ১-২ | 01-06 | নিজের লেখা ৩০ line-এর config |
| ৩-৪ | 07-10 | দুই ফোন, database, voicemail failover |
| ৫-৬ | 11-14 | বাসার NAT-এর পেছন থেকে call, দুই PBX |
| ৭ | 15-16 | নিজের server-এ নিজে আক্রমণ |
| ৮-৯ | 17-22 | Browser থেকে call, BLF |
| ১০ | 23-25 | API দিয়ে routing, Lua-তে একবার |
| ১১ | 26-28 | এক server মেরে call চালু, load test |
| ১২ | 29-30 | পুরো SBC, document সহ |

দিনে ১-২ ঘণ্টা, সপ্তাহে ৫ দিন ধরে।

---

## 35.2 পাঁচটা প্রকল্প, portfolio-র জন্য

| # | প্রকল্প | কী প্রমাণ করে |
|---|---|---|
| ১ | ২ Asterisk-এর সামনে load balancer, ভিডিওতে failover | [13](13-dispatcher.md) |
| ২ | Browser থেকে call-এর ছোট website | [17](17-webrtc.md) |
| ৩ | দুই provider-এর LCR, সাথে CDR report | [14](14-trunk-lcr.md) |
| ৪ | HA জোড়া, VIP বদল | [26](26-ha.md) |
| ৫ | SBC, নকশার document সহ | [29](29-sbc-project.md) |

GitHub-এ দিন: config (password ছাড়া), ছবি, test-এর output, আর "কেন এভাবে"।

---

## 35.3 Interview-র ২৫ প্রশ্ন

<details><summary><b>Beginner (১-৮)</b></summary>

1. **Kamailio কি PBX?** না, SIP proxy ও registrar। কণ্ঠ, IVR, voicemail করে না।
2. **Proxy ও B2BUA-র পার্থক্য?** Proxy একই call হাতবদল করে, B2BUA দুটো আলাদা call জোড়ে।
3. **`record_route()` কেন?** যেন BYE, ACK, re-INVITE-ও আমার ভেতর দিয়ে যায়।
4. **`$ru` আর `$du`?** `$ru` কাকে চাই, `$du` এখন কোথায় পাঠাব।
5. **401 ও 407?** 401 registrar বা server, 407 proxy চায়।
6. **Stateless ও stateful?** `forward()` মনে রাখে না। `t_relay()` retransmission, fork, failover সামলায়।
7. **ACK-এর উত্তর হয়?** না, কখনো না।
8. **`save()` আর `lookup()`?** খাতায় লেখা, খাতা থেকে `$ru`/`$du` বানানো।

</details>

<details><summary><b>Intermediate (৯-১৭)</b></summary>

9. **৩২ সেকেন্ডে call কাটে, কেন?** 200 OK-র ACK পৌঁছায়নি। Contact, Record-Route, NAT।
10. **`nat_uac_test("19")`?** 1+2+16: private Contact, Via-IP অমিল, port অমিল।
11. **failure_route-এর প্রথম line?** `if (t_is_canceled()) exit;`
12. **কোন code-এ failover নয়?** 486, 603, 487।
13. **`$var` ও `$avp`?** `$var` worker-এর, failure_route-এ হারায়। `$avp` transaction-এর সাথে থাকে।
14. **Dispatcher algorithm 4 ও 10?** Round robin, আর যার call কম।
15. **একদিকে কথা, প্রথমে কী দেখবেন?** দুই দিকের SDP-র `c=`, তারপর RTP port।
16. **Open relay কীভাবে ঠেকান?** From ও R-URI-র domain নিজের না হলে 403, বাকিদের password।
17. **`use_domain` কী করে?** AOR-এ domain যোগ করে, multi-tenant-এ বাধ্যতামূলক।

</details>

<details><summary><b>Expert (১৮-২৫)</b></summary>

18. **Worker আটকে গেলে কীভাবে বুঝবেন?** `Recv-Q`, `kamctl trap`, `latency_limit_action`।
19. **`t_suspend` কখন?** বাইরের উত্তরের অপেক্ষায়, worker মুক্ত রেখে: push, async API।
20. **`topoh` ও `topos`?** `topoh` mask করে message-এই রাখে। `topos` সরিয়ে storage-এ রাখে, header ছোট।
21. **HA-তে register তালিকা কীভাবে?** DMQ usrloc, বা shared DB।
22. **shm ও pkg?** shm সবার, pkg প্রতি process-এর।
23. **`dialog` timeout-এ কথা থামে?** শুধু `send_bye` থাকলে।
24. **WebRTC ফোন থেকে SIP ফোনে কী কী বদলায়?** WSS→UDP, DTLS-SRTP→RTP, ICE বাদ, rtcp-mux ভাঙা, দরকারে codec।
25. **১০,০০০ চলমান call, গড় ৩ মিনিট, CPS?** প্রায় ৫৬।

</details>

---

## 35.4 কাজ কোথায়

| কাজ | কী জানতে হয় |
|---|---|
| Freelance | SBC, dispatcher, WebRTC, "one-way audio" সারানো |
| VoIP কোম্পানি | HA, monitoring, LCR, billing |
| CPaaS, call center software | WebRTC, API, KEMI |
| Telecom operator | IMS, Diameter |

আসল কাজের উদাহরণ, ধাপে ধাপে সমাধান: [Asterisk ও Voice Freelance Jobs](../asterisk-jobs/README.md), বিশেষ করে [SBC, FreeSWITCH, WebRTC](../asterisk-jobs/17-sbc-freeswitch-webrtc.md)। Client পাওয়া: [Upwork course](../upwork/README.md)।

---

## 35.5 শেখা চালিয়ে যাওয়া

| কোথায় | কেন |
|---|---|
| `kamailio.org/docs/modules/stable/` | প্রতি module-এর README। ⭐ প্রতিদিন একটা |
| `kamailio.org/wiki/` | Core cookbook, variable, upgrade |
| Source-এর `etc/kamailio.cfg`, `misc/examples/` | আসল উদাহরণ |
| `sr-users` mailing list | প্রশ্ন, আর পুরনো উত্তর |
| Kamailio World | বার্ষিক সম্মেলন, ভিডিও online |
| RFC 3261, 3581, 5626, 8599 | SIP, rport, outbound, push |

সাথে পড়ুন: [Asterisk course](../asterisk/README.md)।

---

## 35.6 Expert মানে কী

- অনুমান না করে **trace** দেখেন
- প্রতিটা line-এর **কেন** বলতে পারেন
- ভাঙার আগেই জানেন ভাঙলে কী হবে, কারণ নিজে ভেঙে দেখেছেন
- "জানি না, দেখে বলছি" বলতে পারেন

---

## ✅ শেষ Checkpoint

- [ ] ফাঁকা file থেকে register + call-এর config লিখতে পারি
- [ ] অন্যের ৫০০ line config পড়ে ছবি এঁকে দিতে পারি
- [ ] পাঁচটা প্রকল্পের অন্তত তিনটা GitHub-এ

## 🧪 শেষ Practice

একটা নতুন VM, ৪ ঘণ্টা, internet আছে, এই course বন্ধ: TLS, database user, দুই PBX-এ failover, rtpengine, ban। শেষে বন্ধুকে call করুন।

---

[⬅ পূর্ববর্তী: Cheatsheet](34-cheatsheet.md) | [Course home](README.md)
