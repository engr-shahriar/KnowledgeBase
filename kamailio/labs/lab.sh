#!/bin/sh
# Kamailio lab চালানোর ছোট হাতিয়ার
cd "$(dirname "$0")" || exit 1
c="docker compose"
pick() { (cd cfg && ls "$1"*.cfg | head -1); }
case "$1" in
  up)    [ -f .env ] || echo "CFG=05-hello.cfg" > .env
         [ -f etc/tls/lab.key ] || mkcert=1
         docker image inspect kamlab >/dev/null 2>&1 || $c build kam1        # প্রথমবার ৩-১০ মিনিট
         $c up -d && [ -z "$mkcert" ] || docker exec ua sh /lab/tools/mkcert.sh ;;
  db)    docker exec ua sh /lab/tools/makedb.sh ;;                        # database বানানো
  use)   f=$(pick "$2"); [ -n "$f" ] || exit 1                            # lab.sh use 07
         docker exec ua kamailio -c -A MY_IP='"172.30.0.5"' -f "/lab/cfg/$f" > /tmp/kamcheck 2>&1 || { grep -E 'CRITICAL|ERROR' /tmp/kamcheck; exit 1; }
         echo "CFG=$f" > .env; $c up -d kam1 2>/dev/null; docker stop -t 2 kam1 >/dev/null
         docker exec ua mariadb -h172.30.0.8 -ukamailio -pkamailiorw kamailio -e 'delete from dialog; delete from dialog_vars; delete from location' 2>/dev/null   # আগের পরীক্ষার register ও ভূত call মোছা (Module 18)
         docker start kam1 >/dev/null; sleep 2
         [ "$(docker inspect -f "{{.State.Running}}" kam1)" = true ] || { echo "চালু হয়নি:"; docker logs --tail 40 kam1 2>&1 | grep -E "ERROR|CRITICAL"; exit 1; }
         echo "kam1 এখন চালাচ্ছে: $f" ;;
  test)  docker exec ua python3 /lab/tests/test.py "$2" ;;                # lab.sh test 07
  phone) shift; docker exec -it ua python3 /lab/tools/phone.py "$@" ;;
  sip)   docker exec -it kam1 sngrep port 5060 ;;                         # SIP চোখে দেখা
  cmd)   shift; docker exec kam1 kamcmd "$@" ;;                           # lab.sh cmd core.uptime
  rtp)   shift; docker exec rtp python3 -c "import socket,sys; c=socket.create_connection(('127.0.0.1',9900)); c.sendall((' '.join(sys.argv[1:])+'\n').encode()); c.shutdown(1); print(c.makefile().read())" "$@" ;;   # rtpengine-কে প্রশ্ন
  log)   docker logs -f --tail 40 kam1 ;;
  sql)   docker exec -it ua mariadb -h 172.30.0.8 -ukamailio -pkamailiorw kamailio ;;
  ha)    $c --profile ha up -d kam2; docker restart -t 1 kam2 >/dev/null   # আগে: lab.sh use 26
         for k in "kam1 150" "kam2 100"; do set -- $k; docker exec -d "$1" sh /lab/etc/keepalived.sh "$2"; done; sleep 6
         docker exec kam1 ip -br a show eth0 ;;
  trunk-test) rm -f .go; (while [ ! -f .go ]; do sleep .1; done; rm -f .go; docker exec provider asterisk -rx 'channel originate Local/8809600000001@to-kamailio application Wait 3') & docker exec ua python3 /lab/tests/test.py 14b ;;
  load)  docker exec -d attacker sipp -sn uas -i 172.30.0.200 -p 5080 -nd -bg >/dev/null 2>&1     # আগে: SHM=1024 ./lab.sh use 27
         docker exec ua sipp -sf /lab/tools/load.xml 172.30.0.5 -s 100 -r "${2:-300}" -m $(( ${2:-300} * 8 )) -l 100000 -trace_stat -stf /tmp/load.csv -fd 1 >/dev/null 2>&1
         docker exec ua sh -c "tail -1 /tmp/load.csv | awk -F';' '{print \"সফল \" \$16 \", ব্যর্থ \" \$18}'"
         docker exec kam1 kamcmd core.shmmem m | grep -E 'max_used|total' ;;
  ha-test) rm -f .kill; (while [ ! -f .kill ]; do sleep .1; done; docker kill kam1 >/dev/null; rm -f .kill) & docker exec ua python3 /lab/tests/test.py 26b ;;
  down)  $c --profile ha down ;;
  *)     echo "ব্যবহার: ./lab.sh up | db | use NN | test NN | phone ... | sip | cmd ... | rtp ... | log | sql | ha | ha-test | trunk-test | load CPS | down" ;;
esac
