# Module 14: nftables দিয়ে পূর্ণ Server Firewall

[⬅ পূর্ববর্তী: nftables Basics](13-nftables-basics.md) | [Course home](README.md) | [পরবর্তী: nftables Advanced ➡](15-nftables-advanced.md)

**Level:** Intermediate → Advanced · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 14.1 Command নয়, file ⭐

পেশাদাররা nftables হাতে command দিয়ে চালান না, পুরো firewall একটা **file**-এ লেখেন:

- পড়া যায়, comment থাকে, Git-এ রাখা যায়
- `nft -c -f` দিয়ে আগে পরীক্ষা করা যায়
- `nft -f` **সবটা একসাথে** বসায়। এক জায়গায় ভুল থাকলে কিছুই বদলায় না (atomic)

| Distro | File |
|---|---|
| 🟠 Debian/Ubuntu | `/etc/nftables.conf` |
| 🔴 RHEL | `/etc/sysconfig/nftables.conf` (সেখান থেকে `include "/etc/nftables/fw.nft"`) |

পুরো file: [`labs/conf/nftables.conf`](labs/conf/nftables.conf)। এখন টুকরো টুকরো করে বুঝি।

---

## 14.2 শুরু: চলক ও পরিষ্কার

```nft
#!/usr/sbin/nft -f
define OFFICE4 = { 198.51.100.10 }
define OFFICE6 = { 2001:db8:1::10 }
define WEB     = { 80, 443 }

table inet fw
delete table inet fw
```

| লাইন | মানে |
|---|---|
| `#!/usr/sbin/nft -f` | এই file `nft` দিয়ে চালাও |
| `define OFFICE4 = ...` | ডাকনাম। IP বদলালে এক জায়গায় বদলাবেন, ব্যবহার `$OFFICE4` |
| `table inet fw` | বাক্স না থাকলে বানাও |
| `delete table inet fw` | এবার মোছো |

শেষ দুই লাইনের কৌশল: প্রথমবার চালালে বাক্স নেই, শুধু `delete` দিলে error হতো। আগে বানিয়ে মুছলে সবসময় কাজ করে।

⚠️ অনেক tutorial-এ শুরুতে `flush ruleset` থাকে। তাতে **Docker ও fail2ban-এর নিয়মও মুছে যায়**। আমরা শুধু নিজের বাক্স মুছি।

---

## 14.3 Set: তালিকা

```nft
    set blocklist4 {
        type ipv4_addr
        flags interval, timeout
        auto-merge
    }
```

| লাইন | মানে |
|---|---|
| `type ipv4_addr` | এতে IPv4 ঠিকানা থাকবে |
| `flags interval` | পুরো network-ও রাখা যাবে (`203.0.113.0/24`) |
| `flags timeout` | নির্দিষ্ট সময় পর নিজে মুছবে |
| `auto-merge` | পাশাপাশি/একই ঠিকানা হলে জুড়ে নাও |

চলন্ত firewall-এ, কোনো reload ছাড়া:

```bash
nft add element inet fw blocklist4 '{ 198.51.100.66 timeout 1h }'
nft list set inet fw blocklist4
nft delete element inet fw blocklist4 '{ 198.51.100.66 }'
```

⚠️ File আবার load করলে হাতে যোগ করা element হারায়। স্থায়ী চাইলে file-এ `elements = { ... }` লিখুন।

---

## 14.4 input chain, লাইন ধরে ধরে ⭐

```nft
    chain input {
        type filter hook input priority filter; policy drop;

        iif "lo" accept
        ct state vmap { established : accept, related : accept, invalid : drop }

        ip saddr @blocklist4 counter drop

        icmp type echo-request limit rate 5/second burst 10 packets accept
        icmpv6 type { nd-neighbor-solicit, nd-neighbor-advert, nd-router-advert,
                      nd-router-solicit, packet-too-big, destination-unreachable,
                      time-exceeded, parameter-problem } accept
        icmpv6 type echo-request limit rate 5/second burst 10 packets accept

        tcp dport 22 ct state new jump ssh_guard
        tcp dport $WEB ct state new counter accept

        limit rate 5/minute burst 5 packets log prefix "NFT-DROP: "
        counter comment "যা কোনো নিয়মে মেলেনি"
    }
```

| লাইন | বাংলায় |
|---|---|
| `policy drop` | না মিললে ফেলে দাও। File একবারে বসে, তাই এখানে শুরুতেই লেখা নিরাপদ |
| `iif "lo" accept` | নিজের সাথে কথা |
| `ct state vmap { ... }` | **vmap** = "মান দেখে সিদ্ধান্ত"-র টেবিল। এক লাইনে তিন নিয়ম |
| `ip saddr @blocklist4` | `@` মানে "এই set-এ আছে?" |
| `limit rate 5/second burst 10 packets` | টোকেনের বাক্স (Module 11) |
| `icmpv6 type { nd-... }` | IPv6 বেঁচে থাকার জন্য জরুরি বার্তা |
| `jump ssh_guard` | অন্য তাকে গিয়ে দেখো |
| `counter` (শেষে) | কতগুলো কিছুতেই মেলেনি |

---

## 14.5 SSH পাহারা: প্রতি IP-র আলাদা হিসাব

```nft
    set ssh_flood4 {
        type ipv4_addr
        flags dynamic, timeout
        size 65535
        timeout 1m
    }

    chain ssh_guard {
        ip saddr $OFFICE4 add @ssh_flood4 { ip saddr limit rate over 5/minute burst 5 packets } counter drop
        ip saddr $OFFICE4 counter accept
        ip6 saddr $OFFICE6 counter accept
        counter drop
    }
```

প্রথম নিয়মটা কঠিন, তাই ধীরে:

```
ip saddr $OFFICE4                      office থেকে এলে,
add @ssh_flood4 { ip saddr             তার IP নোটবুকে লেখো, আর তার নিজের বাক্সে
   limit rate over 5/minute            যদি মিনিটে ৫টার **বেশি** হয়ে যায়
   burst 5 packets }                   (হঠাৎ ৫টা মাফ),
counter drop                           তাহলে গোনো ও ফেলে দাও
```

| `flags dynamic` | নিয়ম নিজেই এই set-এ লিখতে পারবে |
|---|---|
| `size 65535` | সর্বোচ্চ কতটা IP মনে রাখবে (memory বাঁচাতে) |
| `timeout 1m` | ১ মিনিট চুপ থাকলে ভুলে যাও |

Lab-এর আসল counter, পরপর অনেকগুলো চেষ্টার পর:

```
ip saddr 198.51.100.10 add @ssh_flood4 { ... } counter packets 8 bytes 480 drop
ip saddr 198.51.100.10 counter packets 5 bytes 300 accept
counter packets 2 bytes 120 drop
```

৫টা ঢুকেছে, ৮টা বেশি তাড়াহুড়োয় বাদ, আর ২টা office-ই নয় (hacker)।

---

## 14.6 বাকি দুই দরজা

```nft
    chain forward { type filter hook forward priority filter; policy drop; }
    chain output  { type filter hook output  priority filter; policy accept; }
```

⚠️ এই server-এ **Docker** থাকলে `forward`-এ `policy drop` দিলে container-এর network থেমে যাবে: nftables-এ এক table-এর `accept` অন্য table-এর `drop`-কে হারাতে পারে না। তখন এই `forward` chain-টা বাদ দিন আর Module 16-এর Docker অংশ দেখুন।

---

## 14.7 প্রয়োগের ধাপ ⭐⭐

```bash
# ০. OFFICE4 / OFFICE6 নিজের IP দিয়ে বদলান! (জানতে: echo $SSH_CLIENT)
nano conf/nftables.conf

# ১. বানান পরীক্ষা
sudo nft -c -f conf/nftables.conf            # -c = check, কিছু বদলায় না

# ২. নিরাপত্তা জাল সহ বসানো
sudo bash safe-apply.sh -t 60 -- nft -f conf/nftables.conf
#    নতুন terminal থেকে SSH পরীক্ষা → yes

# ৩. স্থায়ী
sudo cp conf/nftables.conf /etc/nftables.conf     # 🔴 RHEL: /etc/nftables/fw.nft + include
sudo systemctl enable nftables

# ৪. অন্য দারোয়ান বন্ধ (থাকলে)
sudo ufw disable                                  # 🔴 sudo systemctl disable --now firewalld
```

⚠️ `systemctl restart nftables` বা `stop` করলে Debian/Ubuntu-র service `nft flush ruleset` চালায়: Docker/fail2ban-এর নিয়মও যায়, আর `stop`-এ সব দরজা খুলে যায়। Config বদলালে ব্যবহার করুন `sudo systemctl reload nftables` বা `sudo nft -f /etc/nftables.conf`।

ফল (আসল):

```
from     to                22        80        443       3306      8080      ping
hacker   198.51.100.20     timeout   open      open      timeout   timeout   yes
office   198.51.100.20     open      open      open      timeout   timeout   yes
```

---

## 14.8 Log পড়া

```bash
sudo journalctl -k -g 'NFT-DROP' -n 20
```

```
NFT-DROP: IN=wan0 OUT= MAC=... SRC=198.51.100.66 DST=198.51.100.20 LEN=60 ... PROTO=TCP SPT=42914 DPT=3306 ... SYN
```

(প্রতিটা অংশের মানে [Module 09](09-ufw-in-depth.md)-এর Logging অংশে।) netlab-এ দেখতে আগে: `sudo sysctl -w net.netfilter.nf_log_all_netns=1`, তারপর `sudo dmesg | grep NFT-DROP`।

---

## 14.9 নিজের server-এর জন্য বদল

| Server | যোগ করুন (`tcp dport $WEB`-এর নিচে) |
|---|---|
| Database | `ip saddr 10.0.1.20 tcp dport 5432 accept`, আর `$WEB` লাইন বাদ |
| Mail | `tcp dport { 25, 465, 587, 993 } accept` |
| DNS | `meta l4proto { tcp, udp } th dport 53 accept` |
| WireGuard | `udp dport 51820 accept` ও `iifname "wg0" tcp dport 22 accept` |
| HTTP/3 | `udp dport 443 accept` |
| Monitoring | `ip saddr 10.0.1.5 tcp dport 9100 accept` |

---

## ✅ Checkpoint

- [ ] File → `-c` → safe-apply → enable
- [ ] `flush ruleset`-এর বদলে `delete table` কেন
- [ ] vmap ও `@set` পড়তে পারি
- [ ] `limit rate over` মানে "বেশি হলে মিলবে"
- [ ] `restart nftables`-এর বিপদ

## 🧪 Practice

1. netlab-এ file বসিয়ে `test`, তারপর hacker-কে `blocklist4`-এ দিয়ে আবার `test`।
2. File-এ ইচ্ছা করে একটা বানান ভুল করে `nft -f` চালান। পুরনো firewall কি অক্ষত?
3. "শুধু office থেকে 8080" যোগ করুন।
4. VM-এ স্থায়ী করে reboot দিন, `nft list ruleset` মেলান।

---

[⬅ পূর্ববর্তী: nftables Basics](13-nftables-basics.md) | [Course home](README.md) | [পরবর্তী: nftables Advanced ➡](15-nftables-advanced.md)
