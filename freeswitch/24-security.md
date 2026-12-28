# Module 24: Security: hacker, toll fraud, ২০২৬-এর গর্ত

[⬅ পূর্ববর্তী: AI কণ্ঠ agent জোড়া](23-ai-voice-agent.md) | [Course home](README.md) | [পরবর্তী: Log ➡](25-logs-and-debugging.md)

**Level:** Expert · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![সাত স্তরের দেয়াল](images/security-layers.svg)

## 24.1 তারা কী চায়

টাকা। আপনার server দিয়ে বিদেশি দামি নম্বরে call করে, সেই নম্বরের আয়ের ভাগ পায় তারা, bill আপনার। এক রাতে লাখ টাকা হতে পারে, সাধারণত শুক্রবার রাতে, যখন কেউ দেখছে না।

Internet-এ SIP port খুললে কিছুক্ষণের মধ্যেই `sipvicious`, `friendly-scanner` আসে। এটা ব্যক্তিগত নয়, robot সবাইকে চেষ্টা করে।

## 24.2 ২০২৬: আগে update

🔴 **FreeSWITCH 1.11.3-এর নিচে থাকলে আজই update।**

| CVE | কী হয় | সমাধান |
|---|---|---|
| ⭐ **CVE-2026-116779** (9.8/10) | একটা SIP `MESSAGE` দিয়ে login ছাড়াই command চালানো। সত্যিকারের আক্রমণে ব্যবহৃত | 1.11.3+ এ `enable-chat-api-proto` default বন্ধ। **চালু করবেন না** |
| **CVE-2026-116786** | Login করা user `REFER` দিয়ে নিষিদ্ধ জায়গায় call | Transfer বোতাম না লাগলে `disable-transfer=true` |
| **CVE-2026-116790** | WebRTC-র ICE যাচাই হয় না | `ice_verify_message_integrity=true` |
| **CVE-2026-119293** | বাইরের packet দিয়ে কণ্ঠ টেনে নেওয়া | নিচের দুই RTP variable |
| **CVE-2026-116785** | `mod_xml_rpc` | ⭐ Module-টা load-ই করবেন না |
| **CVE-2026-119292** | RTP-র বন্যা | 1.11.2+ |

⚠️ শুধু update করলেই সব বন্ধ হয় না: ICE ও RTP-র দুটো **নিজে চালু করতে হয়**। `vars.xml`-এ (প্রতিটা আলাদা line):

```xml
<X-PRE-PROCESS cmd="set" data="ice_verify_message_integrity=true"/>
<X-PRE-PROCESS cmd="set" data="rtp_dtls_client_cert_verify_mode=fingerprint"/>
<X-PRE-PROCESS cmd="set" data="rtp_auto_adjustment_wait_for_advertised_ms=1000"/>
<X-PRE-PROCESS cmd="set" data="rtp_packet_not_advertised_reject_threshold=10"/>
<X-PRE-PROCESS cmd="set" data="disable_system_api_commands=true"/>
```

| Line | মানে |
|---|---|
| তৃতীয় | SDP-তে লেখা ঠিকানা থেকে কণ্ঠ আসার জন্য ১ সেকেন্ড অপেক্ষা, তারপর অন্য ঠিকানা মানো |
| চতুর্থ | অচেনা ঠিকানার packet এত হলে বাদ |
| পঞ্চম | Dialplan/ESL থেকে `system` দিয়ে shell command চলবে না |

`1000` আর `10` **এই course-এর বাছা মান**, FreeSWITCH-এর official কোনো সুপারিশ পাইনি। এই মান দিয়ে lab-এর সব call আর Chrome phone ঠিক চলেছে। NAT-এর পেছনের ফোনে শুরুতে শব্দ দেরি হলে আগে এ দুটো কমিয়ে দেখুন।

সত্যি বন্ধ কি না, নিজের server-এ পরীক্ষা করতে login ছাড়া একটা `MESSAGE` পাঠান; উত্তর `407` হওয়া চাই। এই course-এ `api+status` ঠিকানায় পাঠিয়ে `407` পেয়েছি।

খবর রাখুন: FreeSWITCH-এর [GitHub security page](https://github.com/signalwire/freeswitch/security/advisories)-এ "Watch"।

## 24.3 Toll fraud ঠেকানো: সবচেয়ে কাজের ছয়টা

1. **Password** লম্বা random, প্রত্যেকের আলাদা ([Module 08](08-directory-users.md))
2. **আন্তর্জাতিক নিয়ম নেই**, অথবা শুধু নির্দিষ্ট দেশ, নির্দিষ্ট user
3. **`limit`**: একজন একসাথে ২টার বেশি নয় ([Module 07](07-dialplan-advanced.md))
4. **Provider-এ prepaid বা দৈনিক সীমা**। ⭐ বাকি সব দেয়াল ভাঙলেও এটা থাকে
5. **`public` context-এ outbound নেই** ([Module 05](05-sip-rtp-sofia.md))
6. **রাতে alert**: ঘণ্টায় এত call-এর বেশি হলে message ([Module 29](29-operations.md))

দৈনিক call-এর সীমা, dialplan-এ:

```xml
<action application="limit" data="hash daily ${sip_auth_username}_${strftime(%Y%m%d)} 200/86400 !CALL_REJECTED"/>
```

`200/86400` মানে ৮৬৪০০ সেকেন্ডে (এক দিন) সর্বোচ্চ ২০০ call।

## 24.4 দরজা বন্ধ করা

```bash
nft list ruleset
```

`/etc/nftables.conf`-এর মূল অংশ:

```
table inet fs {
  set office { type ipv4_addr; flags interval; elements = { 198.51.100.0/24 } }
  set providers { type ipv4_addr; elements = { 203.0.113.10, 203.0.113.11 } }
  chain input {
    type filter hook input priority 0; policy drop;
    ct state established,related accept
    iif lo accept
    ip saddr @office tcp dport 22 accept
    ip saddr @office meta l4proto { tcp, udp } th dport { 5060, 5061 } accept
    ip saddr @providers udp dport 5080 accept
    tcp dport { 443, 7443 } accept
    udp dport 16384-32768 accept
  }
}
```

🔴 নিজের IP `office`-এ না দিয়ে চালালে SSH থেকে বের হয়ে যাবেন। আগে `nft -c -f /etc/nftables.conf` (শুধু পরীক্ষা), আর আরেকটা SSH window খোলা রাখুন।

| Port | বাইরে? |
|---|---|
| 8021 (ESL) | 🔴 কখনো না |
| 8080 (`mod_xml_rpc`) | 🔴 module-ই নয় |
| 5066 (plain ws) | না |
| 8081/8082 (verto) | ব্যবহার না করলে module বন্ধ |
| 5060 | ⭐ Mobile user থাকলে TLS 5061 + fail2ban, অথবা VPN |

## 24.5 fail2ban: পুরনো filter কাজ করে না

🔴 **এটা অনেকের server-এ চুপচাপ ভাঙা।** fail2ban-এর সাথে আসা `freeswitch` filter নতুন log-এর একটা line-ও চেনে না, কারণ এখন সময়ের পরে CPU-র হিসাব লেখা থাকে:

```
2026-12-28 17:20:11.284024 99.07% [WARNING] sofia_reg.c:1793 SIP auth failure (REGISTER)...
```

আমরা মেপেছি: fail2ban 1.0.2, ২০,১৪৪ line, মিলেছে **০**। `99.07%` বাদ দিলে একই line মেলে। তাই course-এর নিজের filter:

```bash
cp labs/ops/fail2ban-freeswitch.conf /etc/fail2ban/filter.d/freeswitch-lab.conf
cp labs/ops/fail2ban-jail.conf /etc/fail2ban/jail.d/freeswitch-lab.conf
nano /etc/fail2ban/jail.d/freeswitch-lab.conf
fail2ban-regex /var/log/freeswitch/freeswitch.log /etc/fail2ban/filter.d/freeswitch-lab.conf | tail -8
systemctl restart fail2ban
fail2ban-client status freeswitch-lab
```

⭐ `nano`-তে `ignoreip`-এ নিজের অফিস দিন, না হলে একজনের ভুল password-এ পুরো অফিস আটকাবে।

`internal.xml`-এ `log-auth-failures=true` লাগে (`install.sh` দেয়)। Filter `fail2ban-regex` দিয়ে পরীক্ষিত; সত্যিকার ban হওয়া পর্যন্ত চালানো হয়নি, নিজের একটা test IP দিয়ে দেখে নিন।

## 24.6 ভেতর থেকে শক্ত করা

| কাজ | কীভাবে |
|---|---|
| Default password | `default_password` লম্বা; ESL `ClueCon` বদলানো |
| ⭐ অব্যবহৃত user | 1000-1019-এর যেগুলো লাগে না, file সরান |
| ⭐ `public.xml`-এর `public_extensions` | Vanilla-তে বাইরের যে কেউ সরাসরি 1000-1019-এ রিং দিতে পারে: রাতে ভূতুড়ে call! মুছুন |
| `88`, `779` (আড়ি পাতা) | [Module 11](11-office-features.md)-এর supervisor সংস্করণ |
| অব্যবহৃত module | `modules.conf.xml`-এ মন্তব্য: `mod_verto`, `mod_xml_rpc`, `mod_skinny`, `mod_signalwire` |
| Presence/chat না লাগলে | Profile-এ `enable-chat=false` |
| FreeSWITCH-এর user | `freeswitch`, root নয় |
| Config-এর অনুমতি | `chmod -R o-rwx /etc/freeswitch` |
| Server নিজে | [Hardening course](../hardening/README.md) |

1.11.2 থেকে `switch.conf.xml`-এ `<interface-allowlist>` দিয়ে কোন কোন application/API চলবে তার তালিকাও করা যায়; এখন কী কী আছে দেখতে `fs_cli -x 'interface_allowlist_dump'`।

## 24.7 হ্যাক হয়েছে মনে হলে

1. **Provider-এ outbound বন্ধ করান** (ফোন করে), তারপর `fs_cli -x 'fsctl pause outbound'` আর `hupall`
2. Log ও CDR **copy** করে রাখুন, মুছবেন না
3. CDR-এ দেখুন কোন user, কোন IP। সেই password বদলান, `sofia profile internal flush_inbound_reg 1005@192.168.1.10 reboot`
4. CVE-র পথে ঢুকে থাকলে server আর বিশ্বাস করবেন না: নতুন server, শুধু যাচাই করা config, সব password নতুন

## Practice

1. অন্য machine থেকে `nmap -sU -sT -p 5060,5061,5080,7443,8021,8080,8081 আপনার-IP`: যা খোলা থাকার কথা শুধু তা-ই?
2. ভুল password দিয়ে ৬ বার login চেষ্টা, `fail2ban-client status freeswitch-lab`।
3. [Module 24](24-security.md)-এর টেবিল ধরে নিজের server-এর checklist বানিয়ে টিক দিন।

**Checkpoint:** Update-এর পরেও কোন দুটো সুরক্ষা নিজে চালু করতে হয়?

---

[⬅ পূর্ববর্তী: AI কণ্ঠ agent জোড়া](23-ai-voice-agent.md) | [Course home](README.md) | [পরবর্তী: Log ➡](25-logs-and-debugging.md)
