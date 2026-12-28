# Module 22: WebRTC: browser থেকেই ফোন

[⬅ পূর্ববর্তী: TLS ও SRTP](21-tls-srtp.md) | [Course home](README.md) | [পরবর্তী: AI কণ্ঠ agent জোড়া ➡](23-ai-voice-agent.md)

**Level:** Advanced · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Browser থেকে FreeSWITCH](images/webrtc.svg)

## 22.1 কী কী লাগে

Browser সাধারণ SIP/RTP পারে না। তার নিয়ম:

| Browser চায় | FreeSWITCH-এ |
|---|---|
| **WSS** (TLS দিয়ে WebSocket)-এ SIP | `wss-binding` `:7443` (vanilla-তে চালু) |
| **DTLS-SRTP** কণ্ঠ | নিজে নিজেই |
| **ICE**: পথ খোঁজা | নিজে নিজেই, ACL ঠিক থাকলে |
| **HTTPS** page | না হলে browser mic-ই দেয় না |

মানে browser-এর জন্য encryption পছন্দ নয়, বাধ্যতামূলক।

FreeSWITCH-এ আলাদা কিছু বসাতে হয় না। ⭐ একই user 1001 desk phone-এ আর browser-এ, দুটোতেই login করতে পারে ([Module 08](08-directory-users.md)-এর `multiple-registrations`)।

## 22.2 Course-এর webphone

`labs/webrtc/`: এক page-এর ফোন, [JsSIP](https://jssip.net) দিয়ে।

```bash
cd labs/webrtc
./build.sh
mkdir -p /var/www/webphone
cp index.html jssip.js /var/www/webphone/
cp nginx.conf /etc/nginx/conf.d/webphone.conf
nano /etc/nginx/conf.d/webphone.conf
nginx -t && systemctl reload nginx
```

`nginx.conf`-এ domain, certificate আর FreeSWITCH-এর IP বসান। তারপর `https://phone.example.com` খুলে 1001 ও password দিয়ে login, `7001` call।

মূল code মাত্র এতটুকু:

```js
const ua = new JsSIP.UA({
  sockets: [new JsSIP.WebSocketInterface("wss://phone.example.com/ws")],
  uri: "sip:1001@192.168.1.10",
  password: pw,
});
ua.on("newRTCSession", ({ session }) => { /* call এলো বা গেল */ });
ua.start();
ua.call("sip:1002@192.168.1.10", { mediaConstraints: { audio: true, video: false } });
```

## 22.3 দুই ফাঁদ, দুটোই সত্যি পড়েছি

🔴 **ফাঁদ ১: nginx থেকে plain `ws` 5066-এ দেওয়া।** অনেক guide-এ তা-ই লেখা। কিন্তু JsSIP `Via` header-এ লেখে `WSS`, আর সেটা plain দরজায় এলে FreeSWITCH **চুপচাপ উত্তর দেয় না**। Page-এ শুধু "login হচ্ছে..." ঝুলে থাকে, log-এ error নেই।

✅ `proxy_pass https://192.168.1.10:7443;` দিন, plain `http://...:5066` নয়।

```nginx
location /ws {
    proxy_pass https://192.168.1.10:7443;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_read_timeout 3600s;
}
```

`proxy_read_timeout` না দিলে ৬০ সেকেন্ড চুপ থাকলে nginx সংযোগ কাটে।

🔴 **ফাঁদ ২: একই LAN-এ call কাটে, `INCOMPATIBLE_DESTINATION`।** Log-এ:

```
NO candidate ACL defined, Defaulting to wan.auto
... no suitable candidates
```

FreeSWITCH default-এ শুধু public IP-র candidate মানে। LAN-এর জন্য `internal.xml`-এ:

```xml
<param name="apply-candidate-acl" value="localnet.auto"/>
<param name="apply-candidate-acl" value="rfc1918.auto"/>
<param name="apply-candidate-acl" value="wan.auto"/>
```

`install.sh` এটা বসায়। Profile restart লাগে।

## 22.4 Internet থেকে: STUN আর TURN

| অবস্থা | কী লাগে |
|---|---|
| FreeSWITCH-এর public IP আছে, RTP port খোলা | কিছু না, বেশির ভাগ সময়ই চলে |
| FreeSWITCH NAT-এর পেছনে | `ext-rtp-ip` ঠিক, port forward ([Module 16](16-nat-codec-media.md)) |
| User-এর অফিস/হোটেল UDP আটকায় | **TURN** server, TCP 443-এ |

TURN মানে মাঝের একজন যে কণ্ঠ বয়ে দেয়। `coturn`:

```bash
apt install -y coturn
```

`/etc/turnserver.conf`:

```
listening-port=3478
tls-listening-port=5349
fingerprint
use-auth-secret
static-auth-secret=লম্বা-random
realm=turn.example.com
cert=/etc/letsencrypt/live/turn.example.com/fullchain.pem
pkey=/etc/letsencrypt/live/turn.example.com/privkey.pem
no-multicast-peers
denied-peer-ip=10.0.0.0-10.255.255.255
denied-peer-ip=192.168.0.0-192.168.255.255
denied-peer-ip=172.16.0.0-172.31.255.255
```

⭐ `denied-peer-ip` না দিলে TURN দিয়ে বাইরের লোক আপনার ভেতরের network-এ ঢুকতে পারে। (FreeSWITCH-এর নিজের private IP-তে পৌঁছাতে হলে শুধু সেটাকে `allowed-peer-ip` দিন।)

Page-এ: `ua.call(target, { pcConfig: { iceServers: [{ urls: "turns:turn.example.com:5349", username, credential }] } })`। `username/credential` server থেকে অল্প সময়ের জন্য বানিয়ে দিন, page-এ স্থায়ী password নয়।

TURN অংশ এই course-এ চালিয়ে দেখা হয়নি।

## 22.5 দেখা ও সমাধান

Chrome-এ `chrome://webrtc-internals`: ICE state, codec, packet হারানো, সব।

| লক্ষণ | কারণ |
|---|---|
| `getUserMedia` error | Page HTTPS নয়, বা mic-এর অনুমতি নেই |
| Login হয় না, log-এ কিছু নেই | ফাঁদ ১, বা certificate ভুল (page-এর console দেখুন) |
| Call সাথে সাথে কাটে | ফাঁদ ২ |
| লাগে, ১০ সেকেন্ড পর কাটে, শব্দ নেই | ICE পথ পায়নি: RTP port/`ext-rtp-ip`/TURN |
| শব্দ এক দিকে | Page-এ `<audio autoplay>`-এ stream বসেনি, বা user প্রথমে click করেনি |

পরীক্ষায় আসল Chrome দিয়ে: ডায়াল ও আসা দুই দিকের call, Opus ও PCMU, দুই দিকে কণ্ঠ, packet হারানো শূন্য।

## 22.6 Production-এর জন্য

- Password page-এ রাখবেন না। User login করলে server **অল্প সময়ের** SIP password দিক (`mod_xml_curl`, [Module 20](20-xml-curl-database.md))
- `apply-inbound-acl` নয়, বরং fail2ban + `limit` (browser-এর IP যেকোনো)
- Mobile browser পেছনে গেলে WebSocket কাটে। আসা call-এর জন্য push notification সহ app লাগে
- `verto` (FreeSWITCH-এর নিজের JSON protocol) আরেক পথ, বড় video meeting-এ সুবিধার। সাধারণ ফোনের জন্য SIP over WSS বেশি চলে

## Practice

1. Webphone থেকে 1002-তে call, তারপর 1002 থেকে webphone-এ।
2. Page-এ mute বোতাম (`session.mute()`) আর hold (`session.hold()`) যোগ করুন।
3. `webrtc-internals`-এ codec কোনটা, আর কত ms delay, লিখে রাখুন।

**Checkpoint:** Plain ws-এ proxy করলে কেন কাজ করে না, আর LAN-এ candidate ACL কেন লাগে।

---

[⬅ পূর্ববর্তী: TLS ও SRTP](21-tls-srtp.md) | [Course home](README.md) | [পরবর্তী: AI কণ্ঠ agent জোড়া ➡](23-ai-voice-agent.md)
