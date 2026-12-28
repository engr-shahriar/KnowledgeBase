#!/usr/bin/env python3
"""VICIdial Non-Agent API-র ছোট client। বাড়তি library লাগে না।

  export VICI_URL=http://localhost:8080 VICI_USER=apiuser VICI_PASS=LabApi2026
  python3 vici_api.py call version
  python3 vici_api.py call lead_search phone_number=2025550110 header=YES
  python3 vici_api.py load leads.csv --list 1001        # phone_number,first_name,last_name,...
"""
import argparse, csv, os, re, sys, time, urllib.parse, urllib.request

URL = os.environ.get("VICI_URL", "http://localhost:8080").rstrip("/") + "/vicidial/non_agent_api.php"


def call(function, **params):
    data = {"source": "pyclient", "user": os.environ["VICI_USER"], "pass": os.environ["VICI_PASS"],
            "function": function, **params}
    # POST ব্যবহার করি, যাতে password web server-এর access log-এ না লেখা হয়
    req = urllib.request.Request(URL, urllib.parse.urlencode(data).encode())
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.read().decode(errors="replace").strip()
        except OSError as e:
            if attempt == 2:
                raise SystemExit(f"API ধরা গেল না: {e}")
            time.sleep(2 ** attempt)


def load(path, list_id, rate):
    ok = dup = bad = 0
    with open(path, newline="", encoding="utf-8-sig") as f:
        for n, row in enumerate(csv.DictReader(f), 2):
            phone = re.sub(r"\D", "", row.pop("phone_number", "") or "")
            if len(phone) == 11 and phone[0] == "1":
                phone = phone[1:]
            if len(phone) != 10:
                bad += 1
                print(f"লাইন {n}: নম্বর ঠিক নয়")
                continue
            fields = {k: v for k, v in row.items() if k and v}
            out = call("add_lead", phone_number=phone, phone_code="1", list_id=list_id,
                       duplicate_check="DUPLIST", **fields)
            if out.startswith("SUCCESS"):
                ok += 1
            elif "DUPLICATE" in out:
                dup += 1
            else:
                bad += 1
                print(f"লাইন {n}: {out}")
            time.sleep(1 / rate)
    print(f"যোগ {ok}, আগে থেকেই ছিল {dup}, বাদ {bad}")
    return bad == 0


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("call")
    c.add_argument("function")
    c.add_argument("params", nargs="*", help="key=value")
    l = sub.add_parser("load")
    l.add_argument("csv")
    l.add_argument("--list", required=True)
    l.add_argument("--rate", type=float, default=10, help="সেকেন্ডে কয়টা")
    a = p.parse_args()
    if a.cmd == "call":
        out = call(a.function, **dict(x.split("=", 1) for x in a.params))
        print(out)
        sys.exit(out.startswith("ERROR"))
    sys.exit(not load(a.csv, a.list, a.rate))
