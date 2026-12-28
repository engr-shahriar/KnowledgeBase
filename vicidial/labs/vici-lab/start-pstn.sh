#!/bin/bash
# pstn: নকল provider + গ্রাহক। "phones" লিখে চালালে: দুটো agent ফোন, নিজে register করে, নিজে ধরে
set -e
MOD=$(dirname "$(find /usr/lib -name res_pjsip.so | head -1)")
sed "s#MODDIR#$MOD#" /etc/lab/asterisk.conf > /etc/asterisk/asterisk.conf
cp /etc/lab/pstn/*.conf /etc/asterisk/
: > /etc/asterisk/phones.conf
[ "$1" = phones ] && for p in cc101 cc102; do cat >> /etc/asterisk/phones.conf <<P
[$p-auth]
type=auth
auth_type=userpass
username=$p
password=LabPhone2026
[$p-reg]
type=registration
outbound_auth=$p-auth
server_uri=sip:172.30.7.10
client_uri=sip:$p@172.30.7.10
contact_user=$p
retry_interval=10
fatal_retry_interval=10
forbidden_retry_interval=10
auth_rejection_permanent=no
P
done
printf '[modules]\nautoload=yes\nnoload=chan_sip.so\nnoload=chan_iax2.so\n' > /etc/asterisk/modules.conf
exec asterisk -fvvv
