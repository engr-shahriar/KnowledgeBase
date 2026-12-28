#!/bin/bash
# প্রথমবার: database বানায়, VICIdial বসায়। পরের বার: শুধু চালু করে।
set -e
IP=172.30.7.10
SRC=/usr/src/vicidial
mkdir -p /run/mysqld /run/asterisk /var/spool/asterisk/monitor /var/spool/asterisk/monitorDONE
chown mysql:mysql /run/mysqld
chmod o+x /var/spool/asterisk      # Apache যেন ভেতরের RECORDINGS পর্যন্ত পৌঁছাতে পারে, না হলে 403
[ -d /var/lib/mysql/mysql ] || mariadb-install-db --user=mysql >/dev/null
mariadbd-safe --user=mysql >/dev/null 2>&1 &
until mariadb-admin ping --silent 2>/dev/null; do sleep 1; done

FIRST=0
if [ ! -d /var/lib/mysql/asterisk ]; then
  FIRST=1
  echo "== ১. Database ও user"
  mariadb <<SQL
CREATE DATABASE asterisk DEFAULT CHARACTER SET utf8 COLLATE utf8_unicode_ci;
CREATE USER 'cron'@'localhost' IDENTIFIED BY '1234', 'cron'@'%' IDENTIFIED BY '1234';
CREATE USER 'custom'@'localhost' IDENTIFIED BY 'custom1234', 'custom'@'%' IDENTIFIED BY 'custom1234';
GRANT SELECT,CREATE,ALTER,INSERT,UPDATE,DELETE,LOCK TABLES ON asterisk.* TO 'cron'@'localhost','cron'@'%';
GRANT SELECT,CREATE,ALTER,INSERT,UPDATE,DELETE,LOCK TABLES ON asterisk.* TO 'custom'@'localhost','custom'@'%';
SQL
  echo "== ২. Table (৩৪৬টা)"
  mariadb asterisk < $SRC/extras/MySQL_AST_CREATE_tables.sql
  sed "s/10\.10\.10\.15/$IP/g; s/TESTast/dial1/" $SRC/extras/first_server_install.sql | mariadb asterisk
fi

if [ ! -f /etc/astguiclient.conf ]; then
  echo "== ৩. install.pl: code ঠিক জায়গায় বসায়"
  cd $SRC
  perl install.pl --no-prompt --copy_sample_conf_files --asterisk_version=20.X \
    --web=/var/www/html --server_ip=$IP --DB_server=localhost --DB_database=asterisk \
    --DB_user=cron --DB_pass=1234 --active_keepalives=1234568C > /var/log/astguiclient/install.log 2>&1
  MOD=$(dirname "$(find /usr/lib -name res_pjsip.so | head -1)")
  sed "s#MODDIR#$MOD#" /etc/lab/asterisk.conf > /etc/asterisk/asterisk.conf
  printf '[modules]\nautoload=yes\nnoload=chan_sip.so\n' > /etc/asterisk/modules.conf
  sed -i "s/0.0.0.0:5061/0.0.0.0:5060/; /SERVER_EXTERNAL_IP/d" /etc/asterisk/pjsip.conf
  # keepalive প্রথমবার এগুলো লেখার আগেই Asterisk ওঠে। File না থাকলে ConfBridge load-ই হয় না।
  for f in pjsip pjsip_wizard confbridge musiconhold meetme extensions voicemail sip iax; do touch /etc/asterisk/$f-vicidial.conf; done
  sed -i 's/^bindaddr = 0.0.0.0/bindaddr = 127.0.0.1/' /etc/asterisk/manager.conf
  chown -R www-data /var/www/html
fi

if [ $FIRST = 1 ]; then
  echo "== ৪. Lab-এর campaign, agent, ফোন, provider, lead"
  mariadb asterisk < /etc/lab/seed.sql
fi

echo "== ৫. Web, Asterisk, cron"
apache2ctl start
/usr/share/astguiclient/start_asterisk_boot.pl >/dev/null
crontab /etc/lab/crontab
echo "== তৈরি: http://localhost:8080/vicidial/admin.php"
exec cron -f
