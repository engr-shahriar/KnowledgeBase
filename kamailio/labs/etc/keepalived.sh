#!/bin/sh
# keepalived চালু করে: kam1-এ `keepalived.sh 150`, kam2-তে `keepalived.sh 100`
me=$(hostname -i | awk '{print $1}'); peer=172.30.0.5; [ "$me" = "$peer" ] && peer=172.30.0.6
dev=$(ip -o addr show | awk -v ip="$me" '$4 ~ ip"/" {print $2; exit}')
sed "s/@ME@/$me/; s/@PEER@/$peer/; s/@DEV@/$dev/g; s/@PRIO@/$1/" /lab/etc/keepalived.conf > /tmp/keepalived.conf
rm -f /run/keepalived.pid /run/vrrp.pid                         # container restart-এ পুরনো pid file থেকে যায়, তখন keepalived চালু হয় না
exec keepalived -n -l -f /tmp/keepalived.conf
