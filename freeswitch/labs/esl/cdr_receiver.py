"""mod_json_cdr থেকে call-এর হিসাব নিয়ে SQLite-এ রাখে।

  python3 cdr_receiver.py                 # 127.0.0.1:8091
  python3 cdr_receiver.py report          # দিনের সারাংশ
  python3 cdr_receiver.py import DIR      # server বন্ধ থাকার সময়ের জমা file
"""
import glob
import json
import sqlite3
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DB = "cdr.db"
COLS = ("uuid", "direction", "start_stamp", "answer_stamp", "end_stamp", "duration", "billsec",
        "hangup_cause", "accountcode", "read_codec", "sip_hangup_disposition", "rtp_audio_in_mos")


def db():
    c = sqlite3.connect(DB, timeout=10)
    c.execute(f"CREATE TABLE IF NOT EXISTS cdr({', '.join(COLS)}, caller, callee, PRIMARY KEY(uuid))")
    return c


def save(raw):
    d = json.loads(raw)
    v = d.get("variables", {})
    flow = d.get("callflow") or [{}]
    prof = flow[-1].get("caller_profile", {})       # শেষেরটা = call-এর প্রথম গন্তব্য
    row = [v.get(k) for k in COLS] + [prof.get("caller_id_number"), prof.get("destination_number")]
    with db() as c:                                 # একই CDR দুবার এলেও এক row
        c.execute(f"INSERT OR REPLACE INTO cdr VALUES({','.join('?' * len(row))})", row)
    print(v.get("start_stamp"), row[-2], "->", row[-1], v.get("hangup_cause"), v.get("billsec"), flush=True)


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            save(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            code = 200
        except Exception as e:
            print("ভুল:", e, flush=True)
            code = 500                              # ২০০ না পেলে FreeSWITCH disk-এ রেখে দেয়
        self.send_response(code)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *a):
        pass


def report():
    print("দিন         call  ধরেছে  ASR%  গড় কথা(s)")
    for r in db().execute("""SELECT substr(start_stamp,1,10), COUNT(*), SUM(billsec+0>0),
            ROUND(100.0*SUM(billsec+0>0)/COUNT(*)), ROUND(AVG(CASE WHEN billsec+0>0 THEN billsec END))
            FROM cdr WHERE direction='inbound' GROUP BY 1 ORDER BY 1"""):
        print("%s %5s %6s %5s %9s" % r)


if sys.argv[1:2] == ["report"]:
    report()
elif sys.argv[1:2] == ["import"]:
    for f in glob.glob(sys.argv[2] + "/*.json"):
        with open(f, "rb") as fh:
            save(fh.read())
else:
    ThreadingHTTPServer(("127.0.0.1", 8091), H).serve_forever()
