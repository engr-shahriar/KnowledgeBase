# Module 13: Asterisk (VoIP) সরানো

[⬅ পূর্ববর্তী](12-migrate-web-db.md) | [Course home](README.md) | [পরবর্তী ➡](14-cutover-capstone.md)

**Level:** Expert · **সময়:** ৩ ঘণ্টা

## ১. কেন আলাদা সাবধানতা

SIP signalling (সাধারণত `5060`) আর কথা যায় **RTP**-তে, অনেক UDP port-এ (lab-এ 10000–10100)। SIP message-এর **ভেতরে** IP লেখা থাকে, তাই NAT-এ প্রায়ই "call হয় কিন্তু শব্দ নেই" বা একদিকের শব্দ।

| উপায় | কেমন | কখন |
|---|---|---|
| **`network_mode: host`** | NAT নেই, VM-এর মতোই | ✅ প্রথম পছন্দ |
| bridge + port publish | NAT setting লাগে | isolation দরকার হলে |
| macvlan | নিজস্ব LAN IP | পুরনো IP ধরে রাখা |

## ২. কী কী আনবেন

| VM path | কী |
|---|---|
| `/etc/asterisk/` | সব config |
| `/var/lib/asterisk/` | astdb, sounds, keys |
| `/var/spool/asterisk/` | voicemail, recording |
| `/var/log/asterisk/cdr-csv/` | CDR (রাখতে চাইলে) |

```bash
# পুরনো VM-এ
asterisk -V
asterisk -rx 'module show' > modules.txt
sudo tar czf asterisk-files.tar.gz /etc/asterisk /var/lib/asterisk /var/spool/asterisk
```

**একই major version**-এর image বানান। Lab-এর image Ubuntu 24.04-এর package (Asterisk 20) নেয়; আপনার অন্য version হলে source থেকে build করুন ([Asterisk Module 36](../asterisk/36-docker-ansible-backup-upgrade.md))। পুরনো `chan_sip` থাকলে নতুন version-এ নেই, আগে PJSIP-এ যান।

## ৩. Data volume-এ বসানো

```bash
docker compose up -d pbx
docker compose stop pbx
docker compose run --rm --no-deps -v "$PWD":/in:ro pbx \
  sh -c 'tar xzf /in/asterisk-files.tar.gz -C / var/lib/asterisk var/spool/asterisk \
    && chown -R asterisk:asterisk /var/lib/asterisk /var/spool/asterisk'
docker compose up -d pbx
```

`run --rm` = একবারের কাজের container; `--no-deps` = অন্য service চালু নয়; `-v` = বর্তমান folder ভেতরে `/in`। Config file-গুলো `asterisk/conf/`-এ রেখে compose-এ mount করুন।

## ৪. পরীক্ষা

```bash
docker compose exec pbx asterisk -rx 'pjsip show endpoints'
docker compose exec pbx asterisk -rx 'pjsip show contacts'
docker compose exec pbx asterisk -rx 'dialplan show internal'
docker compose exec pbx asterisk -rvvv          # live console; বের হতে exit
docker compose exec pbx asterisk -rx 'pjsip set logger on'
```

একটা softphone থেকে `6001` register করুন (password lab-এর `pjsip.conf`-এ, আসল কাজে বদলান), `600` dial করে নিজের গলার echo শুনুন। Echo মানে দুই দিকের RTP ঠিক।

⚠️ `host` mode-এ host-এ আগে থেকে Asterisk চললে port সংঘর্ষ হবে, আর host firewall-ই আপনার পাহারা: `5060` শুধু পরিচিত IP-তে খুলুন ([Hardening](../hardening/README.md))।

## ৫. Bridge mode হলে

```yaml
    ports:
      - "5060:5060/udp"
      - "10000-10100:10000-10100/udp"
```

`pjsip.conf`-এর transport-এ:

```ini
external_media_address=203.0.113.10
external_signaling_address=203.0.113.10
local_net=172.16.0.0/12
```

`external_*` = বাইরের দুনিয়াকে যে IP বলা হবে (আপনার আসল IP দিন); `local_net` = এই পরিসরের জন্য সেটা লাগবে না। Endpoint-এ `rtp_symmetric=yes`, `force_rport=yes`, `rewrite_contact=yes`। হাজার হাজার port publish করলে Docker ধীর হয়, তাই পরিসর ছোট রাখুন (প্রতি call-এ সাধারণত ২টা port লাগে)।

## ৬. একদিকের শব্দ? ধাপে ধাপে

1. `rtp set debug on`: packet আসছে ও যাচ্ছে?
2. host-এ `sudo tcpdump -ni any udp portrange 10000-10100`
3. SDP-র `c=` লাইনে কোন IP (`pjsip set logger on`)
4. firewall-এ RTP পরিসর খোলা?

## 🧪 Practice

Lab-এ দুই endpoint (`6002` যোগ করে) বানিয়ে একে অপরকে call করুন।

---

[⬅ পূর্ববর্তী](12-migrate-web-db.md) | [Course home](README.md) | [পরবর্তী ➡](14-cutover-capstone.md)
