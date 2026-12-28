#!/usr/bin/env bash
# প্রতি রাতের logical backup: প্রতি database আলাদা file, checksum, পুরনো মুছে ফেলা
# root হিসেবে চালান (socket login)। বদলাতে: DEST, KEEP_DAYS
set -euo pipefail
DEST=${DEST:-/var/backups/mysql}; KEEP_DAYS=${KEEP_DAYS:-14}
umask 077
mkdir -p "$DEST"
exec 9>"$DEST/.lock"; flock -n 9 || { echo "আরেকটা backup চলছে"; exit 1; }
STAMP=$(date +%F_%H%M%S)
[[ -e $DEST/$STAMP ]] && { sleep 1; STAMP=$(date +%F_%H%M%S); }
OUT=$DEST/$STAMP; TMP=$DEST/.partial-$STAMP
mkdir "$TMP"
trap 'rm -rf "$TMP"; echo "✗ backup ব্যর্থ" >&2' ERR

OPTS=(--single-transaction --routines --triggers --events --hex-blob --no-tablespaces)
[[ $(mysql -BNe 'SELECT @@log_bin') == 1 ]] && OPTS+=(--source-data=2)
[[ $(mysql -BNe 'SELECT @@gtid_mode') == ON ]] && OPTS+=(--set-gtid-purged=COMMENTED)

mapfile -t DBS < <(mysql -BNe "SELECT schema_name FROM information_schema.schemata
  WHERE schema_name NOT IN ('mysql','sys','information_schema','performance_schema')")
((${#DBS[@]})) || { echo "কোনো database পাওয়া গেল না (login ঠিক আছে?)"; false; }
for db in "${DBS[@]}"; do
  mysqldump "${OPTS[@]}" --databases "$db" | gzip > "$TMP/$db.sql.gz"
  zcat "$TMP/$db.sql.gz" | tail -1 | grep -q '^-- Dump completed'
  echo "✓ $db $(du -h "$TMP/$db.sql.gz" | cut -f1)"
done

# user ও permission আলাদা file-এ
mysql -BNe "SELECT CONCAT(QUOTE(user),'@',QUOTE(host)) FROM mysql.user
  WHERE user NOT LIKE 'mysql.%' AND user NOT IN ('root','debian-sys-maint')" |
while read -r u; do
  mysql -BNre "SET print_identified_with_as_hex=ON; SHOW CREATE USER $u" | sed 's/$/;/'
done > "$TMP/users.sql"
mysql -BNe "SELECT CONCAT(QUOTE(user),'@',QUOTE(host)) FROM mysql.user
  WHERE user NOT LIKE 'mysql.%' AND user NOT IN ('root','debian-sys-maint')" |
while read -r u; do mysql -BNre "SHOW GRANTS FOR $u" | sed 's/$/;/'; done >> "$TMP/users.sql"

(cd "$TMP" && sha256sum -- * > SHA256SUMS)
mv -T "$TMP" "$OUT"
trap - ERR
find "$DEST" -mindepth 1 -maxdepth 1 -type d -name '20*' -mtime +"$KEEP_DAYS" -exec rm -rf {} +
echo "✓ শেষ: $OUT ($(du -sh "$OUT" | cut -f1))"
