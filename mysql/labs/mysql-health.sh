#!/usr/bin/env bash
# এক নজরে MySQL-এর স্বাস্থ্য। root হিসেবে চালান। সমস্যা থাকলে exit code 1
set -uo pipefail
q() { mysql -BNe "$1"; }
st() { q "SHOW GLOBAL STATUS LIKE '$1'" | cut -f2; }
W=0; ok() { echo "✓ $*"; }; warn() { echo "⚠ $*"; W=1; }

mysqladmin ping >/dev/null 2>&1 || { echo "✗ MySQL সাড়া দিচ্ছে না"; exit 2; }
up=$(st Uptime); ok "চালু আছে: $((up/86400)) দিন $((up%86400/3600)) ঘণ্টা, version $(q 'SELECT @@version')"

max=$(q 'SELECT @@max_connections'); peak=$(st Max_used_connections); p=$((peak*100/max))
((p>=80)) && warn "Connection চূড়া $peak/$max ($p%)" || ok "Connection চূড়া $peak/$max ($p%)"

d=$(df --output=pcent "$(q 'SELECT @@datadir')" | tail -1 | tr -dc 0-9)
((d>=80)) && warn "Disk $d% ভরা" || ok "Disk $d% ভরা"

r=$(st Innodb_buffer_pool_reads); rr=$(st Innodb_buffer_pool_read_requests)
((rr>0)) && ok "Buffer pool hit: $(awk "BEGIN{printf \"%.2f\", 100-($r*100/$rr)}")%"

l=$(q "SELECT COUNT(*) FROM information_schema.innodb_trx WHERE trx_started < NOW() - INTERVAL 60 SECOND")
((l>0)) && warn "৬০ সেকেন্ডের বেশি খোলা transaction: $l" || ok "লম্বা transaction নেই"

n=$(q "SELECT COUNT(*) FROM information_schema.tables t LEFT JOIN information_schema.table_constraints c
  ON c.table_schema=t.table_schema AND c.table_name=t.table_name AND c.constraint_type='PRIMARY KEY'
  WHERE t.table_type='BASE TABLE' AND c.constraint_name IS NULL
  AND t.table_schema NOT IN ('mysql','sys','information_schema','performance_schema')")
((n>0)) && warn "Primary key ছাড়া table: $n" || ok "সব table-এ primary key আছে"

rep=$(mysql -e 'SHOW REPLICA STATUS\G' --commands 2>/dev/null || mysql -e 'SHOW REPLICA STATUS\G')
if [[ -n $rep ]]; then
  bad=$(grep -E 'Replica_(IO|SQL)_Running:' <<<"$rep" | grep -vc 'Yes')
  lag=$(awk '/Seconds_Behind_Source:/{print $2}' <<<"$rep")
  { ((bad>0)) || [[ $lag == NULL ]] || ((lag>60)); } && warn "Replication: থেমে আছে বা পিছিয়ে ($lag)" || ok "Replication চলছে, পিছিয়ে ${lag}s"
fi
exit $W
