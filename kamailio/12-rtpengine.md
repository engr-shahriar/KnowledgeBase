# Module 12: rtpengine: কণ্ঠের রাস্তা

[⬅ পূর্ববর্তী: NAT](11-nat.md) | [Course home](README.md) | [পরবর্তী: Dispatcher ➡](13-dispatcher.md)

**Level:** Intermediate · **সময়:** ৫ ঘণ্টা

---

## 12.1 Kamailio কণ্ঠ ছোঁয় না

Kamailio শুধু SIP বোঝে। কণ্ঠ (RTP) যায় আলাদা পথে, আর সেই পথ সামলায় **rtpengine** নামের আরেকটা program। Kamailio তাকে UDP-তে আদেশ দেয় (ng protocol, port 2223): "এই call-এর SDP নাও, নিজের ঠিকানা বসিয়ে ফেরত দাও।"

![Kamailio ও rtpengine একসাথে](images/rtpengine.svg)

| কখন লাগে | কেন |
|---|---|
| ফোন NAT-এর পেছনে | দুই পক্ষই একটা public ঠিকানায় কণ্ঠ পাঠায় |
| ভেতরের network লুকাতে | বাইরের কেউ PBX-এর IP দেখে না |
| Browser ↔ সাধারণ ফোন | DTLS-SRTP ↔ RTP বদল ([Module 17](17-webrtc.md)) |
| Codec বদল | Opus ↔ G.711 |
| Recording | কণ্ঠ তার ভেতর দিয়েই যায় |

⚠️ দাম আছে: সব কণ্ঠ আপনার server দিয়ে যাবে। G.711-এ প্রতি call-এ প্রতি দিকে প্রায় ৮৭ kbps, আসা-যাওয়া মিলিয়ে rtpengine-এর network-এ প্রায় ১৭৫ kbps ঢোকে আর ১৭৫ kbps বেরোয়। ১০০০ call মানে প্রায় ১৭৫ Mbps ঢোকা, ১৭৫ Mbps বেরোনো।

---

## 12.2 Install ও setting

| কোথায় | কীভাবে |
|---|---|
| Ubuntu 24.04 | `sudo apt install rtpengine-daemon` (11.5) |
| Debian 13 | `sudo apt install rtpengine-daemon` |
| আরও নতুন | `rtpengine.dfx.at`-এর repository |

`/etc/rtpengine/rtpengine.conf`:

```ini
[rtpengine]
table = -1
interface = 10.0.1.5!203.0.113.20
listen-ng = 127.0.0.1:2223
listen-cli = 127.0.0.1:9900
port-min = 30000
port-max = 40000
timeout = 60
silent-timeout = 3600
log-level = 5
```

| Setting | মানে |
|---|---|
| `table = -1` | Kernel module ছাড়া। বেশি call হলে `0` ও `rtpengine-kernel-dkms` |
| `interface` | `ভেতরের IP!বাইরের IP`। বাইরের IP সরাসরি থাকলে একটাই |
| `listen-ng` | Kamailio-র আদেশ শোনার port। ⚠️ **কখনো** internet-এ খুলবেন না: যে কেউ আপনার call কাটতে পারবে |
| `port-min`, `port-max` | প্রতি call-এ প্রায় ৪টা port। ১০০০০ port মানে প্রায় ২৫০০ call |
| `timeout` | এত সেকেন্ড কোনো কণ্ঠ না এলে call মুছে দাও |

Firewall:

```bash
sudo ufw allow 30000:40000/udp
```

---

## 12.3 Kamailio-র দিক

Config একই: `cfg/11-nat.cfg`। কণ্ঠের অংশটুকু আবার দেখি:

```cfg
branch_route[MEDIA_OUT] {
    if (has_body("application/sdp"))
        rtpengine_manage("replace-origin replace-session-connection ICE=remove");
}
```

`rtpengine_manage()` চালাক: নিজেই বোঝে কোনটা করতে হবে।

| Message | কী করে |
|---|---|
| INVITE + SDP | `offer` |
| 200 OK বা 183 + SDP | `answer` |
| ACK + SDP (offer দেরিতে এলে) | `answer` |
| BYE, CANCEL | `delete` |

### দরকারি flag

| Flag | কাজ |
|---|---|
| `replace-origin` | SDP-র `o=` line-এও নিজের IP |
| `replace-session-connection` | `c=` line-এ নিজের IP |
| `ICE=remove` | সাধারণ ফোনের জন্য ICE বাদ |
| `ICE=force` | Browser-এর জন্য ICE যোগ |
| `RTP/AVP` | ওপাশে সাধারণ RTP |
| `RTP/SAVP` | ওপাশে SRTP (SDES) |
| `UDP/TLS/RTP/SAVPF` | ওপাশে WebRTC |
| `codec-strip-all codec-offer-PCMA` | শুধু PCMA |
| `codec-transcode-opus` | Opus যোগ, দরকারে বদলাও (CPU লাগে) |
| `direction=internal direction=external` | দুই network card-এর মাঝে |
| `record-call=yes` | Recording |

⚠️ **একই SDP দুইবার** rtpengine-এ পাঠাবেন না। যেমন `route`-এ একবার আর `branch_route`-এ আবার। ফল: port এলোমেলো, একদিকে কথা।

---

## 12.4 চোখে দেখা

```bash
./lab.sh rtp list numsessions
./lab.sh rtp list sessions all
./lab.sh rtp list totals
./lab.sh cmd rtpengine.show all
```

নিজের server-এ `listen-cli = 127.0.0.1:9900` থাকলে `rtpengine-ctl list totals`, আর সেটা install না থাকলে:

```bash
echo "list totals" | nc -w 1 127.0.0.1 9900
```

Call চলার সময় `sngrep`-এ SDP মিলিয়ে দেখুন:

| কোন INVITE | `c=` line |
|---|---|
| ফোন → Kamailio | `IN IP4 192.168.1.7` (ফোনের কথা) |
| Kamailio → অন্য ফোন | `IN IP4 172.30.0.7` (rtpengine) ✅ |

---

## 12.5 কয়েকটা rtpengine

```cfg
modparam("rtpengine", "rtpengine_sock", "1 == udp:10.0.1.7:2223=2 udp:10.0.1.8:2223=1")
```

`=2` আর `=1` হলো ওজন। একটা উত্তর না দিলে Kamailio তাকে বাদ রেখে নতুন call অন্যটায় দেয়। Call-ID ধরে বাছে বলে একই call-এর সব আদেশ একই rtpengine-এ যায়।

⚠️ চলমান call-এর কণ্ঠ কিন্তু মরা server-এর সাথেই যায়। সেটা বাঁচাতে হলে rtpengine-এর Redis আর ভাসমান IP লাগে। [Module 26](26-ha.md)।

---

## 12.6 সমস্যা

| লক্ষণ | দেখুন |
|---|---|
| Log-এ `no available proxies` | rtpengine বন্ধ, বা `listen-ng` অন্য IP-তে |
| কথা নেই, `list sessions all`-এ packet 0 | Firewall-এ RTP port বন্ধ |
| কথা একদিকে | এক পক্ষের SDP rtpengine দিয়ে যায়নি: `onreply_route` আছে তো? |
| Hold-এর পর কথা নেই | re-INVITE-এর SDP বাদ পড়েছে: `WITHINDLG`-এও media route |
| কথা ভাঙা ভাঙা | CPU ভরা, `table = -1`, বা network-এ packet হারানো |

⚠️ `$?` মনে রাখুন: `rtpengine_manage()` ব্যর্থ হলেও call চলে, শুধু কথা হয় না। তাই log-এ চোখ রাখুন।

---

## ✅ Checkpoint

- [ ] Kamailio আর rtpengine-এর কাজ আলাদা করে বলতে পারি
- [ ] offer, answer, delete কখন যায় জানি
- [ ] `listen-ng` port কেন লুকানো থাকবে জানি
- [ ] SDP-র `c=` দেখে বলতে পারি কণ্ঠ কোথায় যাবে

## 🧪 Practice

1. `onreply_route[MEDIA_IN]`-এর `rtpengine_manage` line বন্ধ করে test 11 চালান। কোন দিকে কণ্ঠ বন্ধ হলো?
2. `docker stop rtp` দিয়ে call করুন। Kamailio-র log-এ কী এলো? `docker start rtp`।
3. ৫০০ জন একসাথে কথা বলবে। কত bandwidth আর কত port লাগবে, হিসাব করুন।

---

[⬅ পূর্ববর্তী: NAT](11-nat.md) | [Course home](README.md) | [পরবর্তী: Dispatcher ➡](13-dispatcher.md)
