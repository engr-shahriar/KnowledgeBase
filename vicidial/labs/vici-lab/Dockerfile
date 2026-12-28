# শেখার VICIdial, এক container-এ। Production নয়।
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive TZ=America/New_York

# ১. যা যা লাগে: Asterisk 20, MariaDB, Apache + PHP, perl module, screen, sox, lame
RUN apt-get update && apt-get install -y --no-install-recommends \
      asterisk asterisk-modules asterisk-core-sounds-en-gsm asterisk-core-sounds-en-wav \
      mariadb-server apache2 libapache2-mod-php php-mysql php-curl php-gd php-mbstring php-xml php-cli \
      libasterisk-agi-perl libdbi-perl libdbd-mysql-perl libnet-telnet-perl libnet-server-perl libswitch-perl \
      libmail-sendmail-perl libwww-perl libhtml-parser-perl libhtml-tree-perl libhtml-format-perl \
      libspreadsheet-parseexcel-perl libspreadsheet-writeexcel-perl libspreadsheet-xlsx-perl libspreadsheet-read-perl \
      libtext-csv-perl libtext-csv-xs-perl libcrypt-eksblowfish-perl libproc-processtable-perl \
      libunicode-map-perl libmime-tools-perl libio-socket-ssl-perl libjson-perl \
      screen sox lame cron tzdata iproute2 procps curl git ca-certificates sngrep nano less \
 && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone && rm -rf /var/lib/apt/lists/*

# ২. VICIdial-এর code: SVN r4080-এর Git কপি, একটা নির্দিষ্ট commit-এ আটকানো
ARG VICI_COMMIT=a6bd5a6dd9ab6a7ee0d0e4e10ffe68e754ee664a
RUN git init -q /usr/src/vicidial && cd /usr/src/vicidial \
 && git remote add origin https://github.com/ccabrerar/vicidial \
 && git fetch -q --depth 1 origin $VICI_COMMIT && git checkout -q FETCH_HEAD
# Ubuntu 24.04-এর নতুন ps "%a" কে ২৭ অক্ষরে কাটে। VICIdial তখন ভাবে listener মরে গেছে,
# আর ASTVDauto ও ASTsend নিজে বন্ধ হয়ে যায়। তাই "%p %a" বদলে পুরো লাইন দেওয়া pid=,args=।
RUN grep -rl 'ps -o "%p %a"' /usr/src/vicidial/bin | xargs sed -i 's/ps -o "%p %a"/ps -o pid=,args=/'

# ৩. Ubuntu Asterisk-এর data রাখে অন্য folder-এ। VICIdial /var/lib/asterisk চায়।
RUN cp -an /usr/share/asterisk/. /var/lib/asterisk/ \
 && mkdir -p /var/lib/asterisk/agi-bin /var/lib/asterisk/sounds /var/log/astguiclient \
 && cp -an /var/lib/asterisk/sounds/en/. /var/lib/asterisk/sounds/ 2>/dev/null || true

COPY php-vici.ini /etc/php/8.3/apache2/conf.d/90-vici.ini
COPY apache-vici.conf /etc/apache2/conf-enabled/vici.conf
COPY mariadb-vici.cnf /etc/mysql/mariadb.conf.d/90-vici.cnf
COPY asterisk.conf /etc/lab/asterisk.conf
COPY crontab seed.sql start-vici.sh start-pstn.sh /etc/lab/
COPY pstn /etc/lab/pstn
RUN chmod +x /etc/lab/*.sh && rm -f /var/www/html/index.html
EXPOSE 80 5060/udp
CMD ["/etc/lab/start-vici.sh"]
