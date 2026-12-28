# Module 33: সমস্যা সমাধানের playbook

[⬅ পূর্ববর্তী: আসল server-এ বসানো](32-deploy-upgrade.md) | [Course home](README.md) | [পরবর্তী: Cheatsheet ➡](34-cheatsheet.md)

**Level:** Expert · **সময়:** ৩ ঘণ্টা + সবসময় হাতের কাছে

---

## 33.1 সবার আগে: কোথায় ভাঙল

![সমস্যা খোঁজার গাছ](images/troubleshoot.svg)

⭐ অনুমান নয়, **sngrep**। দশটার মধ্যে নয়টা প্রশ্নের উত্তর ladder-এ লেখা থাকে।

```bash
sudo sngrep -d any port 5060
sudo tcpdump -i any -s0 -w /tmp/call.pcap 'port 5060 or udp portrange 30000-40000'
```

তিনটা প্রশ্ন ক্রমে:

1. Packet কি server পর্যন্ত এলো? (না: firewall, DNS, router)
2. Kamailio কি পাঠাল? কোথায়? (না: config, log)
3. উত্তর এলো? কী code?

---

## 33.2 Code দেখে কারণ

| Code | কে দিল | সবচেয়ে সম্ভাব্য কারণ | করুন |
|---|---|---|---|
| 401/407 একবার | Kamailio | স্বাভাবিক | কিছু না |
| 401/407 বারবার | Kamailio | ভুল password, realm মেলে না | [Module 09](09-database-auth.md) |
| 403 | আপনার config | `Not relaying`: domain নিজের নয় | `alias`, `domain` table |
| 404 | `lookup` | Register নেই, বা AOR আলাদা | `ul.dump` |
| 404 Not here (BYE-তে) | `WITHINDLG` | Route header নেই | `record_route()` |
| 408 | `tm` | ওপাশ চুপ | `$du`, firewall |
| 476 / 478 | `tm` | গন্তব্যের নাম DNS-এ নেই | `$ru`, `$du` log |
| 477 | `tm` | পাঠানোই গেল না: connection মরা | TLS/WSS contact পুরনো |
| 480 | ফোন বা আপনি | DND, ঘুমন্ত app | [Module 21](21-message-push.md) |
| 482 / 483 | কেউ একজন | চক্কর: Kamailio ↔ PBX | PBX কার কাছে পাঠাচ্ছে দেখুন |
| 484 | `dialplan` | নম্বরের গঠন | নিয়ম |
| 488 | ফোন, PBX | Codec বা SRTP মেলেনি | SDP, rtpengine flag |
| 500 | `tm`, PBX | `t_relay` ব্যর্থ | log |
| 503 | dispatcher, provider | সব PBX মৃত, বা provider ভরা | `dispatcher.list` |

---

## 33.3 দশটা চেনা রোগ

| # | লক্ষণ | কারণ | ওষুধ |
|---|---|---|---|
| ১ | ৩২ সেকেন্ডে কাটে | ACK হারায়: ভুল Contact | `set_contact_alias()` উত্তরেও |
| ২ | ১৫ বা ৩০ মিনিটে কাটে | Session timer-এর re-INVITE ব্যর্থ | `WITHINDLG`, CSeq |
| ৩ | কথা একদিকে | SDP-র এক পাশ rtpengine দিয়ে যায়নি | `onreply_route` |
| ৪ | কথা নেই | RTP port firewall-এ | 30000-40000/UDP |
| ৫ | Register হয়, call আসে না | NAT দরজা বন্ধ | `natping_interval` |
| ৬ | ভুল মানুষের ফোন বাজে | AOR মিশে গেছে | `use_domain`, `$au != $tU` |
| ৭ | একবার বাজে, দুইবার বাজে | পুরনো contact | `max_contacts`, ছোট expires |
| ৮ | কাটলেও voicemail-এ যায় | `t_is_canceled()` নেই | `failure_route`-এর প্রথম line |
| ৯ | কিছুক্ষণ চলে, তারপর সব থামে | Worker আটকে: DB, DNS, HTTP | `kamctl trap` |
| ১০ | বড় INVITE হারায় | UDP packet ভাঙে (1500 byte-এর বেশি) | TCP/TLS, codec কমান |

---

## 33.4 Log-এর ভাষা

| Log | মানে |
|---|---|
| `parse_headers ... bad` | ভাঙা packet, প্রায়ই scanner |
| `no available proxies` | rtpengine সাড়া দেয় না |
| `could not allocate shared memory` | `-m` বাড়ান |
| `bad socket ... we are not listening on it` | খাতায় এমন socket লেখা, যা এখন নেই |
| `domain [location] not found` | KEMI-তে `preload` নেই |
| `cannot apply msg changes after adding record-route` | ক্রম উল্টো |
| `invalid version N for table X` | DB upgrade বাকি |
| `Too many open files` | `LimitNOFILE` |
| `tcp_send: ... connection not found` | TLS/WSS ফোন চলে গেছে |

---

## 33.5 চালু হয় না

```bash
journalctl -u kamailio -n 50 --no-pager | grep -E 'ERROR|CRITICAL'
kamailio -c -f /etc/kamailio/kamailio.cfg
sudo -u kamailio kamailio -DD -E -f /etc/kamailio/kamailio.cfg     # সামনে চালিয়ে দেখা
```

| Error | কারণ |
|---|---|
| `bind: Address already in use` | আগেরটা চলছে, বা Asterisk 5060-এ |
| `bind: Cannot assign requested address` | `listen`-এর IP এই server-এ নেই (VIP: `ip_free_bind`) |
| `could not open module <x.so>` | Package install হয়নি: `kamailio-tls-modules`, `kamailio-mysql-modules`... |
| `syntax error` line 120 | ভুলটা প্রায়ই ১১৯-এ: `;` বা `}` |
| `Permission denied` | `/run/kamailio`, certificate |

⭐ **প্রথম** ERROR পড়ুন, শেষটা নয়। প্রথমটাই কারণ, বাকি সব তার ফল।

---

## 33.6 তাড়াহুড়োর সময়ের তালিকা (server down)

| মিনিট | কাজ |
|---|---|
| ০-১ | কতজনের সমস্যা? সব না এক কোম্পানি? শেষ কী বদলেছে? |
| ১-৩ | `systemctl status`, `df -h`, `free -m`, `dispatcher.list`, `ss -lunp` |
| ৩-৫ | আজ কিছু বদলালে **ফেরত** যান। কারণ পরে |
| ৫-১০ | Standby-তে সরান। আটকে থাকলে restart-এর আগে `kamctl trap` |
| পরে | কারণ, সময়, সমাধান, আবার না হওয়ার উপায়: এক পাতায় লিখুন |

---

## ✅ Checkpoint

- [ ] sngrep খোলার আগে config-এ হাত দিই না
- [ ] ১০টা রোগের অন্তত ৭টা মুখস্থ

## 🧪 Practice: ইচ্ছা করে ভাঙুন

কাউকে বলুন নিচের একটা গোপনে করতে, আপনি খুঁজুন:

1. `record_route();` মুছে দিন
2. `docker stop rtp`
3. `sql`-এ একজনের `ha1` বদলান
4. `alias="lab.test"` মুছুন
5. dispatcher-এ ভুল IP

---

[⬅ পূর্ববর্তী: আসল server-এ বসানো](32-deploy-upgrade.md) | [Course home](README.md) | [পরবর্তী: Cheatsheet ➡](34-cheatsheet.md)
