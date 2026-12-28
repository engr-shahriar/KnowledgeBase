#!/usr/bin/env bash
# FreeSWITCH 1.11.5 source থেকে (Ubuntu 24.04-এ পরীক্ষিত)। Token লাগে না। ৪ core-এ প্রায় ৫-১০ মিনিট।
set -euo pipefail
FS=${FS:-v1.11.5}; SOFIA=${SOFIA:-v1.13.20}; KS=${KS:-v2.1.0}
SPANDSP=${SPANDSP:-v3.1.2}
SRC=${SRC:-/usr/src/fs}; J=$(nproc)
export DEBIAN_FRONTEND=noninteractive

apt-get update
apt-get install -y git ca-certificates build-essential cmake automake autoconf libtool libtool-bin pkg-config \
  bison nasm yasm python3-dev uuid-dev zlib1g-dev libssl-dev libsrtp2-dev libminiupnpc-dev libnatpmp-dev \
  libpcre2-dev libedit-dev libsqlite3-dev libcurl4-openssl-dev libexpat1-dev libtiff-dev libtpl-dev \
  libdb-dev libgdbm-dev unixodbc-dev libspeex-dev libspeexdsp-dev libldns-dev liblua5.2-dev libopus-dev \
  libpq-dev libsndfile1-dev libmp3lame-dev libshout3-dev libmpg123-dev \
  libavformat-dev libavcodec-dev libswscale-dev libswresample-dev

mkdir -p "$SRC"; cd "$SRC"
get() { [ -d "$2" ] || git clone "https://github.com/$1" "$2"; git -C "$2" checkout -q "$3"; }
get signalwire/libks          libks    "$KS"
get freeswitch/sofia-sip      sofia    "$SOFIA"
get freeswitch/spandsp        spandsp  "$SPANDSP"
[ -d freeswitch ] || git clone --depth 1 -b "$FS" https://github.com/signalwire/freeswitch

( cd libks   && cmake . -DCMAKE_INSTALL_PREFIX=/usr && make -j"$J" install )
( cd sofia   && ./bootstrap.sh && ./configure --prefix=/usr --with-glib=no --without-doxygen --disable-stun && make -j"$J" && make install )
( cd spandsp && ./bootstrap.sh && ./configure --prefix=/usr && make -j"$J" && make install )
ldconfig

cd freeswitch
for m in applications/mod_callcenter applications/mod_curl event_handlers/mod_json_cdr \
         formats/mod_shout xml_int/mod_xml_curl; do
  sed -i "s|^#$m\$|$m|" build/modules.conf.in
done
sed -i 's|^applications/mod_signalwire$|#&|' build/modules.conf.in     # SignalWire cloud লাগলে libsignalwire-c সহ build করুন
./bootstrap.sh -j
./configure --prefix=/usr --localstatedir=/var --sysconfdir=/etc
make -j"$J"
make install
[ "${SOUNDS:-1}" = 1 ] && make cd-sounds-install cd-moh-install       # 8, 16, 32, 48 kHz কণ্ঠ ও music

id freeswitch >/dev/null 2>&1 || useradd -r -d /var/lib/freeswitch -s /usr/sbin/nologin freeswitch
chown -R freeswitch:freeswitch /etc/freeswitch /var/lib/freeswitch /var/log/freeswitch
# default "::" IPv6 ছাড়া server-এ Event Socket চালুই হতে দেয় না, আর বাইরে খোলার দরকারও নেই
sed -i 's/name="listen-ip" value="::"/name="listen-ip" value="127.0.0.1"/' /etc/freeswitch/autoload_configs/event_socket.conf.xml
mkdir -p /run/freeswitch && chown freeswitch:freeswitch /run/freeswitch
if [ -d /run/systemd/system ]; then
  cat > /etc/systemd/system/freeswitch.service <<'U'
[Unit]
Description=FreeSWITCH
Wants=network-online.target
After=network-online.target

[Service]
Type=forking
RuntimeDirectory=freeswitch
PIDFile=/run/freeswitch/freeswitch.pid
ExecStart=/usr/bin/freeswitch -u freeswitch -g freeswitch -ncwait -nonat
Restart=always
RestartSec=3
LimitNOFILE=100000
LimitCORE=infinity
LimitRTPRIO=infinity
UMask=0027

[Install]
WantedBy=multi-user.target
U
  systemctl daemon-reload && systemctl enable --now freeswitch
fi
echo "হয়ে গেছে: fs_cli -x status"
