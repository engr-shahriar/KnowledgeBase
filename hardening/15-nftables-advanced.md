# Module 15: nftables Advanced: Map, Trap, NAT, Synproxy ও Trace

[⬅ পূর্ববর্তী: nftables দিয়ে পূর্ণ Server Firewall](14-nftables-server-firewall.md) | [Course home](README.md) | [পরবর্তী: Firewall বাছাই, Docker, Cloud ও Troubleshooting ➡](16-firewall-choice-docker-cloud.md)

**Level:** Advanced → Expert · **সময়:** ৫ ঘণ্টা · **Hands-on:** হ্যাঁ (netlab-এ)

---

## 15.1 একাধিক table: accept চূড়ান্ত নয়! ⭐⭐

nftables-এ একই চেকপোস্টে অনেক table বসতে পারে: আপনার, Docker-এর, fail2ban-এর। Packet-কে **সবার** কাছ থেকে ছাড় পেতে হয়।

| সিদ্ধান্ত | মানে |
|---|---|
| `drop` | **চূড়ান্ত।** আর কেউ বাঁচাতে পারবে না |
| `accept` | "**আমার** আপত্তি নেই।" পরের table তবু drop করতে পারে |

উপমা: বিমানবন্দরে তিনটা চেকপোস্ট। একটায় আটকালে শেষ। একটায় ছাড়া পেলেও পরেরটায় দেখাতে হবে।

ক্রম ঠিক করে `priority` (ছোট আগে): `raw` −300, `mangle` −150, `dstnat` −100, `filter` 0, `security` 50, `srcnat` 100।

---

## 15.2 Verdict map: লম্বা তালিকা এক লাইনে ⭐

```nft
    map port_policy {
        type inet_service : verdict
        elements = { 22 : jump office_only, 80 : accept, 443 : accept }
    }
    chain input {
        ...
        tcp dport vmap @port_policy
    }
```

অভিধানের মতো: port দাও, সিদ্ধান্ত পাও। ১০০টা port হলেও এক খোঁজেই উত্তর। চলন্ত অবস্থায় নতুন port:

```bash
nft add element inet fw port_policy '{ 8443 : accept }'
```

---

## 15.3 Concatenation: জোড়া শর্ত

"office শুধু 3306 ও 8080-তে; app server শুধু 5432-তে", এমন জোড়ার তালিকা:

```nft
    set office_services {
        type ipv4_addr . inet_service
        elements = { 198.51.100.10 . 3306, 198.51.100.10 . 8080 }
    }
    ...
    ip saddr . tcp dport @office_services accept
```

ডট (` . `) মানে "আর সাথে"। প্রতিটা element = (কে, কোথায়) জোড়া। বড় প্রতিষ্ঠানের firewall এভাবেই ছোট থাকে।

---

## 15.4 Port-scan ফাঁদ 🪤 ⭐

ভালো মানুষ কখনো বন্ধ দরজায় টোকা দেয় না। যে দেয়, তাকে ১০ মিনিটের জন্য পুরো বাদ:

```nft
    set portscan {
        type ipv4_addr
        flags dynamic, timeout
        timeout 10m
        size 65535
    }
    chain input {
        ...
        ip saddr @portscan counter name dropped drop        # তালিকায় থাকলে সব দরজা বন্ধ
        ...                                                 # (দরকারি accept গুলো)
        tcp flags & (fin|syn|rst|ack) == syn ip saddr != 198.51.100.10 \
            add @portscan { ip saddr } counter name dropped drop     # শেষ লাইন: ফাঁদ
    }
```

`tcp flags & (fin|syn|rst|ack) == syn`: এই চারটার মধ্যে শুধু SYN জ্বলছে, মানে নতুন connection।

Lab-এর আসল ফল (hacker):

```
80 → ok        (website ঠিকই দেখল)
3306 → no      (বন্ধ দরজায় টোকা, ফাঁদে পড়ল)
80 → no        (এখন website-ও বন্ধ)
elements = { 198.51.100.66 expires 9m57s992ms }
```

⚠️ সাবধান: source IP জাল করা যায় (spoof)। কেউ আপনার গ্রাহকের বা DNS server-এর IP জাল করে ফাঁদে ফেলতে পারে। তাই timeout ছোট রাখুন, নিজের office/monitoring বাদ দিন, আর ভুল IP-তে আটকে যাওয়া গ্রাহকের কথা ভেবে busy public site-এ এটা ব্যবহার না করাই ভালো।

---

## 15.5 আগেভাগে ছাঁকা (raw priority)

```nft
    chain early {
        type filter hook prerouting priority raw; policy accept;
        fib saddr . iif oif missing counter drop
        tcp flags & (fin|syn) == (fin|syn) counter drop
        tcp flags & (fin|syn|rst|psh|ack|urg) == 0x0 counter drop
    }
```

| লাইন | মানে |
|---|---|
| `priority raw` | conntrack-এর আগে, তাই সস্তা |
| `fib saddr . iif oif missing` | "এই IP-তে উত্তর পাঠাতে হলে কি এই card দিয়েই যেত?" না হলে ঠিকানা জাল |
| `(fin\|syn) == (fin\|syn)` | SYN আর FIN একসাথে: অসম্ভব packet |
| `== 0x0` | কোনো flag নেই (NULL scan) |

⚠️ যেখানে যাওয়া-আসার রাস্তা আলাদা (একাধিক ISP), সেখানে `fib` নিয়ম ভালো packet-ও ফেলবে।

---

## 15.6 NAT

```nft
table inet nat {
    chain prerouting {
        type nat hook prerouting priority dstnat;
        iifname "wan0" tcp dport 9000 dnat ip to 10.0.0.50:80
    }
    chain postrouting {
        type nat hook postrouting priority srcnat;
        ip saddr 10.0.0.0/24 oifname "wan0" masquerade
    }
}
```

`dnat ip to`: `inet` table-এ বলে দিতে হয় এটা IPv4। Forward chain-এ `policy drop` থাকলে অনুমতি দিন:

```nft
    ct state established,related accept
    ct status dnat accept                     # যা কিছু আমরাই DNAT করেছি
    iifname "lan0" oifname "wan0" accept
```

আর `net.ipv4.ip_forward=1`। পুরো চলমান উদাহরণ: [`labs/conf/nftables-advanced.nft`](labs/conf/nftables-advanced.nft):

```bash
sudo ip netns exec hl-server sysctl -w net.ipv4.ip_forward=1
sudo ip netns exec hl-server nft -f conf/nftables-advanced.nft
sudo ip netns exec hl-office curl http://198.51.100.20:9000/
```

---

## 15.7 Synproxy: SYN flood-এর ঢাল

SYN flood = লাখ লাখ "হ্যালো" বলে ফোন কেটে দেওয়া। Synproxy মানে রিসেপশনিস্ট: সে হ্যালোর উত্তর দেয়, ওপাশ সত্যিই কথা বললে তবেই ভেতরে লাইন দেয়।

```nft
table inet sp {
    chain pre {
        type filter hook prerouting priority raw; policy accept;
        iifname "wan0" tcp dport 80 tcp flags syn notrack
    }
    chain in {
        type filter hook input priority filter; policy accept;
        tcp dport 80 ct state invalid,untracked synproxy mss 1460 wscale 7 timestamp sack-perm
        ct state invalid drop
    }
}
```

```bash
sysctl -w net.netfilter.nf_conntrack_tcp_loose=0     # মাঝপথের ACK-কে চেনা ভেবো না
sysctl -w net.ipv4.tcp_syncookies=1 net.ipv4.tcp_timestamps=1
```

`mss`, `wscale` আপনার server-এর আসল মানের সাথে মেলান (tcpdump-এ SYN+ACK দেখে)। সাধারণ server-এ `tcp_syncookies=1`-ই যথেষ্ট; synproxy লাগে বড় হামলায় বা router হিসেবে অন্যকে বাঁচাতে।

---

## 15.8 দেশ বা তালিকা ধরে block

nftables নিজে দেশ চেনে না, IP-র তালিকা চেনে:

```bash
# banned.txt: প্রতি লাইনে একটা IP বা network
{
  echo 'flush set inet fw blocklist4'
  echo 'add element inet fw blocklist4 {'
  grep -E '^[0-9.]+(/[0-9]+)?$' banned.txt | paste -sd,
  echo '}'
} > /tmp/block.nft
sudo nft -c -f /tmp/block.nft && sudo nft -f /tmp/block.nft
```

`grep` শুধু IP-র মতো দেখতে লাইন রাখে, তালিকায় আজেবাজে কিছু থাকলেও firewall-এ ঢোকে না। এটা systemd timer-এ দিনে একবার চালানো যায়।

💡 দেশ ধরে block শব্দ কমায়, নিরাপত্তা নয়: hacker ভাড়া করা VPS দিয়ে যেকোনো দেশ থেকে আসতে পারে।

---

## 15.9 Trace: packet-এর পায়ে GPS ⭐⭐

"আমার packet কোন নিয়মে মরল?"

```bash
# ১. শুধু সন্দেহের packet-এ GPS
nft insert rule inet fw input ip saddr 198.51.100.66 tcp dport 3306 meta nftrace set 1
# ২. দেখো
nft monitor trace
# ৩. অন্য terminal: hacker থেকে 3306-এ চেষ্টা
```

আসল output (সংক্ষেপে):

```
trace id 4615856f inet fw input packet: iif "wan0" ip saddr 198.51.100.66 ... tcp dport 3306 tcp flags == syn
trace id 4615856f inet fw input rule ip saddr 198.51.100.66 tcp dport 3306 meta nftrace set 1 (verdict continue)
trace id 4615856f inet fw input rule limit rate 5/minute ... log prefix "NFT-DROP: " (verdict continue)
trace id 4615856f inet fw input policy drop
```

শেষ লাইনই উত্তর: কোনো নিয়মে মেলেনি, **policy drop**। কাজ শেষে GPS নিয়মটা handle দিয়ে মুছুন।

---

## 15.10 আরও দ্রুত, আরও বড়

| জিনিস | কী | কবে |
|---|---|---|
| **Flowtable** | চেনা forward traffic-কে শর্টকাট রাস্তা | ব্যস্ত router |
| `netdev` ingress | সবার আগে, card-এর মুখে ছাঁকা | DDoS |
| `nft -j` | JSON output | Automation |
| `nft monitor` | নিয়মের বদল লাইভ দেখা | "কে আমার নিয়ম বদলাচ্ছে?" |
| XDP/eBPF | kernel network stack-এরও আগে | কোটি packet/সেকেন্ড |

---

## ✅ Checkpoint

- [ ] `accept` চূড়ান্ত নয়, `drop` চূড়ান্ত
- [ ] vmap, concatenation, dynamic set
- [ ] Port-scan ফাঁদের লাভ ও ঝুঁকি
- [ ] DNAT + forward অনুমতি (`ct status dnat`)
- [ ] `nftrace` + `nft monitor trace`

## 🧪 Practice (netlab)

1. `nftables-advanced.nft` বসিয়ে hacker-কে ফাঁদে ফেলুন, তারপর set থেকে মুক্তি দিন।
2. `port_policy`-তে চলন্ত অবস্থায় 8080 খুলুন ও বন্ধ করুন।
3. দ্বিতীয় একটা table `inet extra` বানিয়ে (priority 10) 80 drop করুন। `fw`-তে accept থাকা সত্ত্বেও কী হয়?
4. Trace দিয়ে প্রমাণ করুন office-এর SSH ঠিক কোন নিয়মে accept হলো।

---

[⬅ পূর্ববর্তী: nftables দিয়ে পূর্ণ Server Firewall](14-nftables-server-firewall.md) | [Course home](README.md) | [পরবর্তী: Firewall বাছাই, Docker, Cloud ও Troubleshooting ➡](16-firewall-choice-docker-cloud.md)
