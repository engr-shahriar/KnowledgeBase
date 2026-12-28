#!/usr/bin/env bash
# Course-এর lab config vanilla FreeSWITCH-এর উপর বসায়। শুধু শেখার VM-এ চালান।
#   sudo ./install.sh            (দ্বিতীয়বার চালালেও password একই থাকে)
set -euo pipefail
cd "$(dirname "$0")"
CONF=${CONF:-/etc/freeswitch}
SCRIPTS=${SCRIPTS:-/usr/share/freeswitch/scripts}
SECRET=${SECRET:-/root/freeswitch-lab.txt}

[ -f "$CONF/vars.xml" ] || { echo "$CONF/vars.xml নেই: আগে FreeSWITCH install করুন (Module 02)"; exit 1; }
B="$CONF.bak-$(date +%Y%m%d-%H%M%S)"
cp -a "$CONF" "$B"
echo "backup: $B"

if [ ! -f "$SECRET" ]; then
  umask 077
  echo "SIP_PASS=$(openssl rand -hex 12)" >  "$SECRET"
  echo "ESL_PASS=$(openssl rand -hex 16)" >> "$SECRET"
  umask 022
fi
. "$SECRET"

# ১. default password আর Event Socket-এর password বদলানো, শুধু 127.0.0.1
sed -i "s/data=\"default_password=[^\"]*\"/data=\"default_password=$SIP_PASS\"/" "$CONF/vars.xml"
sed -i -e "s/name=\"password\" value=\"[^\"]*\"/name=\"password\" value=\"$ESL_PASS\"/" \
       -e 's/name="listen-ip" value="[^"]*"/name="listen-ip" value="127.0.0.1"/' \
       "$CONF/autoload_configs/event_socket.conf.xml"

# ২. lab: STUN লাগবে না, নিজের LAN IP-ই যথেষ্ট
sed -i -E 's/cmd="stun-set" data="(external_(rtp|sip)_ip)=[^"]*"/cmd="set" data="\1=$${local_ip_v4}"/' "$CONF/vars.xml"

# ৩. lab-এর file
cp -r conf/. "$CONF/"
mkdir -p "$SCRIPTS"
cp scripts/*.lua "$SCRIPTS/"

# ৪. বাড়তি module চালু; SignalWire-এর cloud module এই lab-এ লাগে না
M="$CONF/autoload_configs/modules.conf.xml"
sed -i -E 's|<!--[ ]*(<load module="mod_callcenter"/>)[ ]*-->|\1|' "$M"
sed -i -E 's|^([ ]*)(<load module="mod_signalwire"/>)|\1<!-- \2 -->|' "$M"

# ৫. একই LAN-এর browser phone: private IP-র ICE candidate মানা (Module 22)
P="$CONF/sip_profiles/internal.xml"
if ! grep -q 'apply-candidate-acl' "$P"; then
  sed -i 's|^\( *\)<param name="wss-binding".*|&\n\1<param name="apply-candidate-acl" value="localnet.auto"/>\n\1<param name="apply-candidate-acl" value="rfc1918.auto"/>\n\1<param name="apply-candidate-acl" value="wan.auto"/>|' "$P"
fi

# ৬. ২০২৬-এর security fix-গুলোর যে অংশ নিজে চালু করতে হয় (Module 24)
V="$CONF/vars.xml"
if ! grep -q '<X-PRE-PROCESS cmd="set" data="ice_verify_message_integrity' "$V"; then
  sed -i 's|^</include>||' "$V"
  cat >> "$V" <<'X'
  <X-PRE-PROCESS cmd="set" data="ice_verify_message_integrity=true"/>
  <X-PRE-PROCESS cmd="set" data="rtp_dtls_client_cert_verify_mode=fingerprint"/>
  <X-PRE-PROCESS cmd="set" data="rtp_auto_adjustment_wait_for_advertised_ms=1000"/>
  <X-PRE-PROCESS cmd="set" data="rtp_packet_not_advertised_reject_threshold=10"/>
  <X-PRE-PROCESS cmd="set" data="disable_system_api_commands=true"/>
</include>
X
fi
sed -i 's|name="log-auth-failures" value="false"|name="log-auth-failures" value="true"|' "$P"

if id freeswitch >/dev/null 2>&1; then
  chown -R freeswitch:freeswitch "$CONF" "$SCRIPTS"
fi

printf '[default]\nhost     => 127.0.0.1\nport     => 8021\npassword => %s\n' "$ESL_PASS" > /etc/fs_cli.conf
chmod 600 /etc/fs_cli.conf
echo "হয়ে গেছে। Password: $SECRET   এখন: systemctl restart freeswitch"
