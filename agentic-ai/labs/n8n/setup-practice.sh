#!/usr/bin/env bash
# credential ও workflow import করে publish করে। আবার চালালেও সমস্যা নেই।
set -euo pipefail
cd "$(dirname "$0")"
until curl -sf http://localhost:5678/healthz/readiness >/dev/null; do echo "n8n চালু হওয়ার অপেক্ষা..."; sleep 3; done
n8n() { docker compose exec -T n8n n8n "$@"; }
n8n import:credentials --input=/practice-credentials.json
n8n import:workflow --separate --input=/workflows
# sub-workflow (08b) আগে publish করতে হয়, নইলে 08 publish হবে না
for f in workflows/*b-*.json workflows/0?-*.json workflows/10-*.json; do
  id=$(sed -n 's/^  "id": "\(.*\)",$/\1/p' "$f")
  echo "publish: $f"
  n8n publish:workflow --id="$id"
done
echo "webhook চালু হওয়ার অপেক্ষা (আধ মিনিট লাগতে পারে)..."
# token ছাড়া ডাকলে: চালু থাকলে 403, এখনো চালু না হলে 404
for _ in $(seq 30); do
  code=$(curl -s -o /dev/null -w '%{http_code}' -X POST http://localhost:5678/webhook/desk)
  [ "$code" = 403 ] && { echo "✅ প্রস্তুত"; exit 0; }
  sleep 2
done
echo "❌ webhook চালু হয়নি: docker compose logs n8n দেখুন" >&2; exit 1
