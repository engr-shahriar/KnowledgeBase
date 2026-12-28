#!/usr/bin/env bash
# ছোট migration runner: V001__name.sql file গুলো ক্রমে একবার করে চালায়
# ব্যবহার: ./migrate.sh status|up <database> [migrations folder]
set -euo pipefail
CMD=${1:-}; DB=${2:-}; DIR=${3:-migrations}
[[ $CMD =~ ^(status|up)$ && $DB =~ ^[A-Za-z0-9_]+$ ]] || { echo "ব্যবহার: $0 status|up <database> [folder]"; exit 2; }
MYSQL=${MYSQL:-sudo mysql}
q() { $MYSQL --batch --skip-column-names "$DB" -e "$1"; }

q "CREATE TABLE IF NOT EXISTS schema_migrations (
     version VARCHAR(20) PRIMARY KEY, name VARCHAR(200) NOT NULL,
     checksum CHAR(64) NOT NULL, applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP)"

shopt -s nullglob
for f in "$DIR"/V[0-9]*__*.sql; do
  b=$(basename "$f" .sql); v=${b%%__*}; n=${b#*__}
  [[ $b =~ ^V[0-9]+__[A-Za-z0-9_-]+$ ]] || { echo "নাম ঠিক নেই: $f"; exit 1; }
  sum=$(sha256sum "$f" | cut -d' ' -f1)
  old=$(q "SELECT checksum FROM schema_migrations WHERE version='$v'")
  if [[ -n $old ]]; then
    [[ $old == "$sum" ]] || { echo "✗ $b: চালানোর পরে file বদলানো হয়েছে, থামলাম"; exit 1; }
    echo "✓ $b"
  elif [[ $CMD == status ]]; then
    echo "○ $b (বাকি)"
  else
    echo "→ $b চলছে"
    $MYSQL "$DB" < "$f"
    q "INSERT INTO schema_migrations (version,name,checksum) VALUES ('$v','$n','$sum')"
    echo "✓ $b"
  fi
done
