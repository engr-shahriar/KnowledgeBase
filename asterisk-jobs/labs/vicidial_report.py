#!/usr/bin/env python3
"""VICIdial-এর দিনের হিসাব: CSV file, আর চাইলে HTTP API-তে (Supabase বা অন্য কিছু)।

vicidial_report.py 2026-12-28 report.csv        শুধু পড়ে, কিছু বদলায় না
"""
import csv
import json
import os
import sys
import urllib.request

import pymysql

SQL = """
SELECT l.campaign_id, l.user,
       COUNT(*)                                                    AS calls,
       SUM(l.status IN ('SALE'))                                   AS sales,
       SUM(l.status IN ('DROP','PDROP','XDROP'))                   AS drops,
       SUM(l.status IN ('A','AA','AM','AL'))                       AS machines,
       ROUND(AVG(NULLIF(l.length_in_sec, 0)))                      AS avg_seconds
FROM vicidial_log l
WHERE l.call_date >= %s AND l.call_date < %s + INTERVAL 1 DAY
GROUP BY l.campaign_id, l.user ORDER BY l.campaign_id, calls DESC
"""


def main():
    day, path = sys.argv[1:3]
    db = pymysql.connect(host=os.getenv("DB_HOST", "127.0.0.1"), user=os.getenv("DB_USER", "report"),
                         password=os.environ["DB_PASS"], database="asterisk",
                         cursorclass=pymysql.cursors.DictCursor)
    with db.cursor() as cur:
        cur.execute(SQL, (day, day))
        rows = [{"day": day, **{k: (float(v) if hasattr(v, "as_tuple") else v) for k, v in r.items()}}
                for r in cur.fetchall()]
    with open(path, "w", newline="", encoding="utf-8") as f:
        if rows:
            w = csv.DictWriter(f, rows[0])
            w.writeheader()
            w.writerows(rows)
    print(f"{len(rows)} rows -> {path}")
    if (url := os.getenv("PUSH_URL")) and rows:
        key = os.environ["PUSH_KEY"]
        req = urllib.request.Request(url, json.dumps(rows).encode(), {
            "Content-Type": "application/json", "apikey": key, "Authorization": f"Bearer {key}",
            "Prefer": "resolution=merge-duplicates"})
        print("pushed", urllib.request.urlopen(req, timeout=20).status)


main()
