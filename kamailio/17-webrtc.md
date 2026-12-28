# Module 17: WebRTC: Browser থেকে call

[⬅ পূর্ববর্তী: TLS](16-tls.md) | [Course home](README.md) | [পরবর্তী: Dialog ➡](18-dialog.md)

**Level:** Advanced · **সময়:** ৬ ঘণ্টা

---

## 17.1 Browser আর desk phone দুই ভাষায় কথা বলে

![Browser থেকে সাধারণ ফোন](images/webrtc.svg)

| | Browser | সাধারণ SIP ফোন |
|---|---|---|
| SIP-এর বাহন | WebSocket (WSS) | UDP, TCP |
| কণ্ঠের তালা | DTLS-SRTP (বাধ্যতামূলক) | RTP |
| NAT পেরোনো | ICE | rport, relay |
| Audio ও RTCP | এক port (rtcp-mux) | দুই port |
| Codec | Opus, G.711 | G.711, G.729 |

Kamailio WSS ↔ UDP বদলায়, **rtpengine** বাকিটা। দুজনেই দোভাষী।

---

## 17.2 পুরো config, `cfg/17-webrtc.cfg`

```cfg
#!KAMAILIO
# Browser ফোন (WSS 8443) ↔ সাধারণ SIP ফোন (UDP 5060)
#!trydef MY_IP "172.30.0.5"
enable_tls=yes
tls_threads_mode=2
tcp_connection_lifetime=3605
tcp_accept_no_cl=yes                            # ⭐ WebSocket-এর handshake-এ Content-Length থাকে না
loadmodule "tls.so"
modparam("tls", "config", "/lab/etc/tls/tls.cfg")
listen=tls:MY_IP:8443
include_file "common/base.cfg"
include_file "common/auth.cfg"
loadmodule "xhttp.so"
loadmodule "websocket.so"
loadmodule "nathelper.so"
loadmodule "rtpengine.so"

#!define FLB_WEB 7
modparam("nathelper|registrar", "received_avp", "$avp(RECEIVED)")
modparam("rtpengine", "rtpengine_sock", "udp:172.30.0.7:2223")
modparam("websocket", "keepalive_mechanism", 1)
modparam("websocket", "keepalive_timeout", 30)

request_route {
    route(REQINIT);
    if (nat_uac_test("64")) {                   # 64 = WebSocket দিয়ে এসেছে
        force_rport();
        if (is_method("REGISTER")) fix_nated_register();
        else if (is_first_hop()) set_contact_alias();
    }
    if (has_totag() && loose_route()) {
        if (!isdsturiset()) handle_ruri_alias();
        if (is_method("BYE")) rtpengine_delete();
        if (is_method("INVITE|UPDATE|ACK")) { t_on_branch("OFFER"); t_on_reply("ANSWER"); }
        route(RELAY);
    }
    route(WITHINDLG);
    route(AUTH);
    if (is_method("REGISTER")) {
        if ($proto =~ "^ws") setbflag(FLB_WEB);  # এই ফোনটা browser, মনে রাখো
        save("location");
        exit;
    }
    if (is_method("INVITE")) record_route();
    if (!lookup("location")) { sl_send_reply("404", "User not online"); exit; }
    if (is_method("INVITE")) { t_on_branch("OFFER"); t_on_reply("ANSWER"); }
    route(RELAY);
}

# যেদিকে যাচ্ছে তার ভাষায় offer। প্রতিটা branch আলাদা: একজনের browser ও desk phone দুটোই থাকতে পারে
branch_route[OFFER] {
    if (!has_body("application/sdp")) return;
    if (isbflagset(FLB_WEB) || $du =~ "transport=ws" || $ru =~ "transport=ws")
        rtpengine_manage("replace-origin replace-session-connection via-branch=1 UDP/TLS/RTP/SAVPF ICE=force rtcp-mux-offer SDES-off");
    else
        rtpengine_manage("replace-origin replace-session-connection via-branch=1 RTP/AVP ICE=remove rtcp-mux-demux");
}

onreply_route[ANSWER] {
    if ($proto =~ "^ws") set_contact_alias();
    if (!has_body("application/sdp")) return;
    if ($T_req($proto) =~ "^ws")                                # যে call করেছে সে browser
        rtpengine_manage("replace-origin replace-session-connection via-branch=2 UDP/TLS/RTP/SAVPF ICE=force rtcp-mux-accept SDES-off");
    else
        rtpengine_manage("replace-origin replace-session-connection via-branch=2 RTP/AVP ICE=remove rtcp-mux-demux");
}

# Browser-এর দরজা: HTTP দিয়ে ঢুকে WebSocket হয়
event_route[xhttp:request] {
    if ($Rp != 8443) { xhttp_reply("403", "Forbidden", "", ""); exit; }
    if ($hdr(Upgrade) =~ "websocket" && $hdr(Origin) =~ "^https?://(lab\.test|127\.0\.0\.1)(:[0-9]+)?$") {
        if (ws_handle_handshake()) exit;
    }
    xhttp_reply("404", "Not Found", "", "");
}
event_route[websocket:closed] { xlog("L_INFO", "browser চলে গেল $si:$sp\n"); }

include_file "common/routes.cfg"
```

### ক্রম ধরে

| ধাপ | কী হয় |
|---|---|
| ১ | Browser `https`-এর মতো 8443-এ আসে, বলে "WebSocket চাই" |
| ২ | `event_route[xhttp:request]`: `Origin` ঠিক আছে তো? তারপর `ws_handle_handshake()` |
| ৩ | এখন এই connection দিয়ে SIP চলে। `nat_uac_test("64")` ধরতে পারে |
| ৪ | REGISTER: `setbflag(FLB_WEB)`, খাতায় লেখা থাকল এটা browser |
| ৫ | INVITE: **প্রতি branch-এ** দেখা, ওপাশে browser না সাধারণ ফোন, সেই অনুযায়ী rtpengine flag |

⚠️ `tcp_accept_no_cl=yes` না দিলে handshake হয় না। WebSocket-এর HTTP request-এ `Content-Length` নেই, Kamailio তাকে ভাঙা SIP ভাবে।

⚠️ `Origin` পরীক্ষা বাদ দেবেন না। নইলে অন্যের website আপনার server ব্যবহার করবে। ⭐ `lab\.test`-এর জায়গায় নিজের domain দিন।

### দুই flag-দল

| ওপাশে | rtpengine-কে |
|---|---|
| Browser | `UDP/TLS/RTP/SAVPF ICE=force rtcp-mux-offer SDES-off` |
| সাধারণ ফোন | `RTP/AVP ICE=remove rtcp-mux-demux` |

`via-branch=1` আর `2`: একই call-এ একজনের browser ও desk phone দুটোই বাজলে rtpengine যেন দুই branch গুলিয়ে না ফেলে।

---

## 17.3 Browser-এর page

`labs/web/index.html`-এ ছোট একটা webphone। মূল অংশ:

```javascript
const ua = new JsSIP.UA({
  sockets: [new JsSIP.WebSocketInterface('wss://172.30.0.5:8443')],
  uri: 'sip:1001@lab.test',
  password: 'pass1001',
});
ua.on('registered', () => console.log('login হয়েছে'));
ua.on('newRTCSession', ({ session }) => {
  if (session.direction === 'incoming') session.answer({ mediaConstraints: { audio: true } });
  session.connection?.addEventListener('track', e => { audio.srcObject = e.streams[0]; });
});
ua.start();
ua.call('sip:1002@lab.test', { mediaConstraints: { audio: true } });
```

⚠️ Outgoing call-এ `session.connection` সাথে সাথে থাকে। Incoming-এ `peerconnection` event-এর জন্য অপেক্ষা করতে হয়। পুরো code দেখুন `index.html`-এ।

---

## 17.4 চালানো

```bash
./lab.sh use 17
./lab.sh phone --user 1002 --password pass1002 --answer      # এক terminal
sh web/get-jssip.sh                                          # আরেক terminal
```

1. Browser-এ `https://172.30.0.5:8443` খুলে certificate মেনে নিন। (404 দেখাবে, সেটাই ঠিক)
2. `http://127.0.0.1:8099` খুলে login, তারপর 1002-তে call।

Windows বা Mac-এর Docker Desktop-এ `172.30.0.5`-এ সরাসরি যাওয়া যায় না। Linux VM-এর ভেতরে browser চালান, বা port publish করুন।

এটা আসল Chrome-এ JsSIP 3.15.1 দিয়ে পরীক্ষা করা: browser → ফোন ও ফোন → browser, দুই দিকেই কণ্ঠ এসেছে।

---

## 17.5 আসল server-এ বাড়তি যা লাগে

| জিনিস | কেন |
|---|---|
| আসল certificate | Browser নিজে বানানো certificate মানে না, আর WSS-এ "মেনে নিন" বোতামও দেখায় না |
| Page-ও `https` | `http` page-এ microphone খোলে না (শুধু localhost বাদে) |
| Port 443 | অফিসের firewall 8443 আটকায়। Nginx দিয়ে `/ws` পথ Kamailio-তে পাঠানো যায় |
| TURN server | কড়া network যেখানে UDP বন্ধ। coturn দিয়ে TCP 443 |
| ছোট মেয়াদের password | Page-এর code যে কেউ দেখে। স্থায়ী password JavaScript-এ রাখবেন না ⭐ |

শেষটার জন্য `auth_ephemeral` module: আপনার web server ১ ঘণ্টার username ও password বানিয়ে দেয়, Kamailio একই গোপন শব্দ দিয়ে মিলিয়ে নেয়।

---

## 17.6 সমস্যা

| লক্ষণ | কারণ |
|---|---|
| `WebSocket connection failed` | Certificate, port, বা `Origin` মেলেনি |
| Handshake 404 | `Upgrade` header proxy ফেলে দিয়েছে, বা `Origin` |
| `488 Not Acceptable Here` | SDP-র ধরন ভুল: browser-এ `RTP/AVP` গেছে |
| ধরে, কিন্তু কথা নেই | ICE ব্যর্থ। `chrome://webrtc-internals` খুলুন, rtpengine-এর public IP দেখুন |
| Page বন্ধ করলেও call আসে, সময় নষ্ট | পুরনো contact। `event_route[websocket:closed]`-এ মুছুন, বা register মেয়াদ ছোট |
| ৬০ সেকেন্ডে WSS কাটে | Nginx-এর `proxy_read_timeout`, বা `keepalive_timeout` |

---

## ✅ Checkpoint

- [ ] Browser আর desk phone-এর পাঁচটা পার্থক্য বলতে পারি
- [ ] নিজের browser থেকে call করেছি
- [ ] `Origin` পরীক্ষা কেন, জানি
- [ ] Page-এ স্থায়ী password কেন নয়, জানি

## 🧪 Practice

1. `Origin`-এর নিয়ম থেকে `127\.0\.0\.1` বাদ দিয়ে দেখুন কী হয়।
2. `sip_trace` ছাড়াই `xlog` দিয়ে browser-এর পাঠানো INVITE-এর SDP দেখুন।
3. একই 1002-এ browser ও SIP ফোন দুটো login করিয়ে call দিন। দুটোই বাজে?

---

[⬅ পূর্ববর্তী: TLS](16-tls.md) | [Course home](README.md) | [পরবর্তী: Dialog ➡](18-dialog.md)
