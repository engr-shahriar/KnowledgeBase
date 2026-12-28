# Kamailio course-এর lab image: Kamailio 6.1.6 + rtpengine + Asterisk + পরীক্ষার যন্ত্র
# প্রথম stage-এ source থেকে compile, দ্বিতীয় stage-এ শুধু তৈরি জিনিস
FROM ubuntu:24.04 AS build
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates git gcc g++ make flex bison pkg-config python3-dev \
    default-libmysqlclient-dev libssl-dev libcurl4-openssl-dev libxml2-dev \
    libpcre2-dev libunistring-dev libjansson-dev libjson-c-dev libevent-dev \
    libhiredis-dev liblua5.4-dev libmaxminddb-dev uuid-dev libjwt-dev
RUN git clone --depth 1 -b 6.1.6 https://github.com/kamailio/kamailio.git /src
WORKDIR /src
RUN make PREFIX=/usr/local include_modules="db_mysql tls websocket http_client \
    http_async_client jansson json app_lua app_python3s presence presence_xml \
    presence_dialoginfo presence_mwi presence_profile pua pua_dialoginfo pua_usrloc \
    xhttp_prom outbound ndb_redis db_redis topos_redis uuid regex dialplan lcr \
    geoip2 utils jwt cplc rls xcap_client xcap_server" cfg \
 && make -j"$(nproc)" all && make install

FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ca-certificates curl jq iproute2 iputils-ping tcpdump sngrep sip-tester \
    mariadb-client redis-tools python3 lua5.4 openssl keepalived procps \
    libmysqlclient21 libcurl4t64 libxml2 libpcre2-8-0 libunistring5 libjansson4 \
    libjson-c5 libevent-2.1-7t64 libevent-pthreads-2.1-7t64 libhiredis1.1.0 \
    liblua5.4-0 libpython3.12t64 libmaxminddb0 libuuid1 libjwt2 gdb \
    rtpengine-daemon asterisk && rm -rf /var/lib/apt/lists/*
COPY --from=build /usr/local/ /usr/local/
RUN ldconfig && mkdir -p /run/kamailio /etc/kamailio
CMD ["kamailio", "-DD", "-E", "-f", "/etc/kamailio/kamailio.cfg"]
