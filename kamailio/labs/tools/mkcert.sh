#!/bin/sh
# lab-এর নিজের certificate (আসল server-এ Let's Encrypt ব্যবহার করুন)
cd /lab/etc/tls || exit 1
openssl req -x509 -newkey rsa:2048 -nodes -days 365 -subj /CN=lab.test \
  -addext "subjectAltName=DNS:lab.test,IP:172.30.0.5" -keyout lab.key -out lab.crt 2>/dev/null
chmod 644 lab.key; echo "certificate তৈরি"
