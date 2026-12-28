#!/bin/sh
# একই Asterisk config, শুধু নাম আলাদা: SIP উত্তরের Server header দেখে চেনা যায় কে ধরল
cp /lab/pbx/*.conf /etc/asterisk/
sed -i "s/@NAME@/$1/" /etc/asterisk/pjsip.conf
exec asterisk -f
