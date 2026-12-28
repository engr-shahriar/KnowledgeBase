#!/bin/sh
# Kamailio-র সব table বানায়, তারপর lab-এর user ও নমুনা তথ্য ঢোকায়
cp /lab/etc/kamctlrc /usr/local/etc/kamailio/kamctlrc
SQL="mariadb -h 172.30.0.8 -uroot -prootpw"
until $SQL -e 'select 1' >/dev/null 2>&1; do echo "database-এর অপেক্ষা..."; sleep 2; done
# আগের lab থাকলে মুছে নতুন করে (শুধু lab-এ! আসল server-এ কখনো নয়)
$SQL -e "DROP DATABASE IF EXISTS kamailio" 
for u in kamailio kamailioro; do for h in % localhost 172.30.0.8; do $SQL -e "DROP USER IF EXISTS '$u'@'$h'"; done; done
kamdbctl create || exit 1
$SQL kamailio < /lab/sql/seed.sql && echo "database তৈরি, user: 1001 থেকে 1004"
