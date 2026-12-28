#!/bin/sh
# সব module-এর পরীক্ষা, একটার পর একটা (প্রায় ৩ মিনিট)
cd "$(dirname "$0")/.." || exit 1
docker exec ua mariadb -h172.30.0.8 -ukamailio -pkamailiorw kamailio -e 'delete from location' 2>/dev/null
for n in ${*:-05 06 07 08 09 10 11 13 14 15 16 18 20 21 22 23 24 25-kemi-lua 25-kemi-python 29 30}; do
  ./lab.sh use "$n" || continue
  [ "$n" = 13 ] && sleep 5
  timeout 80 ./lab.sh test "${n%%-*}"
  case $n in
    13) docker stop -t 1 pbx1 >/dev/null; ./lab.sh test 13b; docker start pbx1 >/dev/null ;;
    15) docker exec attacker python3 /lab/tests/test.py 15x ;;
    29) docker exec provider python3 /lab/tests/test.py 29b; docker exec pbx1 python3 /lab/tests/test.py 29c ;;
  esac
done
