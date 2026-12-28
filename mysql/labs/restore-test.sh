#!/usr/bin/env bash
# Backup সত্যিই ফেরে কিনা দেখে: আলাদা নামে (restoretest_) ফিরিয়ে table গোনে, তারপর মুছে দেয়
# ব্যবহার (root): ./restore-test.sh /var/backups/mysql/<folder>/shop.sql.gz
set -euo pipefail
F=${1:?backup file দিন}; DB=$(basename "$F" .sql.gz); T=restoretest_$DB
[[ $DB =~ ^[A-Za-z0-9_]+$ ]] || { echo "নাম ঠিক নেই: $DB"; exit 2; }
(cd "$(dirname "$F")" && sha256sum --quiet -c SHA256SUMS) && echo "✓ checksum"
mysql -e "DROP DATABASE IF EXISTS \`$T\`; CREATE DATABASE \`$T\`"
trap 'mysql -e "DROP DATABASE IF EXISTS \`$T\`"' EXIT
zcat "$F" | sed -E "/^(CREATE DATABASE|USE) /d" | mysql "$T"
bad=0
while read -r t; do
  a=$(mysql -BNe "SELECT COUNT(*) FROM \`$DB\`.\`$t\`" 2>/dev/null || echo "নেই")
  b=$(mysql -BNe "SELECT COUNT(*) FROM \`$T\`.\`$t\`")
  printf '%-25s এখন: %-8s backup: %s\n' "$t" "$a" "$b"
  [[ $b == 0 && $a != 0 ]] && bad=1
done < <(mysql -BNe "SELECT table_name FROM information_schema.tables WHERE table_schema='$T' AND table_type='BASE TABLE'")
((bad)) && { echo "✗ কোনো table খালি ফিরেছে"; exit 1; }
echo "✓ restore test পাস"
