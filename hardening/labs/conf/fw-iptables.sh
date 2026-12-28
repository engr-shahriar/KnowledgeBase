#!/usr/bin/env bash
# পূর্ণ iptables firewall (IPv4 + IPv6)। ব্যাখ্যা: Module 11।
# OFFICE4/OFFICE6 আপনার নিজের IP দিয়ে বদলান, নইলে নিজেই আটকে যাবেন!
set -euo pipefail
OFFICE4=${OFFICE4:-198.51.100.10}
OFFICE6=${OFFICE6:-2001:db8:1::10}

# iptables-restore পুরো নিয়মাবলি একবারে বসায়: মাঝপথে আধা-খোলা অবস্থা হয় না।
iptables-restore <<EOF
*filter
:INPUT DROP [0:0]
:FORWARD DROP [0:0]
:OUTPUT ACCEPT [0:0]
:SSH_GUARD - [0:0]
:LOG_DROP - [0:0]
-A INPUT -i lo -j ACCEPT
-A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
-A INPUT -m conntrack --ctstate INVALID -j DROP
-A INPUT -p icmp --icmp-type echo-request -m limit --limit 5/second --limit-burst 10 -j ACCEPT
-A INPUT -p tcp --dport 22 -m conntrack --ctstate NEW -j SSH_GUARD
-A INPUT -p tcp -m multiport --dports 80,443 -m conntrack --ctstate NEW -j ACCEPT
-A INPUT -j LOG_DROP
-A SSH_GUARD ! -s $OFFICE4 -j LOG_DROP
-A SSH_GUARD -m recent --name SSH --update --seconds 60 --hitcount 6 -j LOG_DROP
-A SSH_GUARD -m recent --name SSH --set -j ACCEPT
-A LOG_DROP -m limit --limit 5/minute -j LOG --log-prefix "FW-DROP: "
-A LOG_DROP -j DROP
COMMIT
EOF

ip6tables-restore <<EOF
*filter
:INPUT DROP [0:0]
:FORWARD DROP [0:0]
:OUTPUT ACCEPT [0:0]
:LOG_DROP - [0:0]
-A INPUT -i lo -j ACCEPT
-A INPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
-A INPUT -m conntrack --ctstate INVALID -j DROP
-A INPUT -p ipv6-icmp -j ACCEPT
-A INPUT -p tcp -s $OFFICE6 --dport 22 -m conntrack --ctstate NEW -j ACCEPT
-A INPUT -p tcp -m multiport --dports 80,443 -m conntrack --ctstate NEW -j ACCEPT
-A INPUT -j LOG_DROP
-A LOG_DROP -m limit --limit 5/minute -j LOG --log-prefix "FW6-DROP: "
-A LOG_DROP -j DROP
COMMIT
EOF
echo "iptables ও ip6tables firewall বসেছে।"
