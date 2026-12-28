#!/bin/bash
# Dockerfile build-এর সময় চলে। Ubuntu 26.04-এর Ceph 20.2.0 mgr package-এর দুটো ভুল এড়ায় (শুধু lab-এর জন্য):
#  ১. dashboard এমন 'smb' module খোঁজে যা package-এ নেই  ২. cephadm ছাড়া prometheus module একটা log লাইনে crash করে
set -e
M=/usr/share/ceph/mgr
[ -d "$M/smb" ] || sed -i "/glob('\*.py')/s/if\$/if f.stem != 'smb' and/" "$M/dashboard/controllers/_base_controller.py"
sed -i "s/secure monitoring stack: {e}\\\\n',\$/secure monitoring stack: {e} '/" "$M/prometheus/module.py"
python3 -m py_compile "$M/prometheus/module.py" "$M/dashboard/controllers/_base_controller.py"
