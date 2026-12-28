#!/usr/bin/env python3
"""VICIdial-এর Dispo Call URL ধরার ছোট CRM। বাড়তি কোনো library লাগে না।

চালানো:   CRM_TOKEN=lab-token python3 crm_webhook.py
দেখা:     http://localhost:9100/        (শেষ ৫০টা ফল)
VICIdial: Campaign → Dispo Call URL
  VARhttp://<এই PC-র IP>:9100/dispo?token=lab-token&lead_id=--A--lead_id--B--&phone=--A--phone_number--B--&dispo=--A--dispo--B--&agent=--A--user--B--&talk=--A--talk_time--B--&uid=--A--uniqueid--B--
"""
import hmac, html, os, sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

TOKEN = os.environ.get("CRM_TOKEN", "lab-token")
DB = os.environ.get("CRM_DB", "crm.db")
FIELDS = ("uid", "lead_id", "phone", "dispo", "agent", "talk")


def db():
    con = sqlite3.connect(DB)
    # uid হলো PRIMARY KEY: একই call দুবার এলেও একটাই row থাকে
    con.execute("CREATE TABLE IF NOT EXISTS calls (uid TEXT PRIMARY KEY, lead_id INT, phone TEXT, "
                "dispo TEXT, agent TEXT, talk INT, at TEXT DEFAULT CURRENT_TIMESTAMP)")
    return con


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, text, kind="text/plain"):
        body = text.encode()
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/dispo":
            if not hmac.compare_digest(q.get("token", "").encode(), TOKEN.encode()):
                return self.reply(403, "bad token")
            if not q.get("uid") or not q.get("dispo"):
                return self.reply(400, "uid and dispo required")
            with db() as con:
                con.execute("INSERT INTO calls (uid,lead_id,phone,dispo,agent,talk) VALUES (?,?,?,?,?,?) "
                            "ON CONFLICT(uid) DO UPDATE SET dispo=excluded.dispo, talk=excluded.talk",
                            [q.get(f) for f in FIELDS])
            return self.reply(200, "OK")
        if url.path == "/":
            rows = db().execute("SELECT at,phone,dispo,agent,talk FROM calls ORDER BY at DESC LIMIT 50").fetchall()
            tr = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
            return self.reply(200, f"<h1>CRM</h1><table border=1><tr><th>সময় (UTC)<th>নম্বর<th>ফল<th>Agent<th>সেকেন্ড</tr>{tr}</table>",
                              "text/html")
        self.reply(404, "not found")

    def log_message(self, fmt, *args):
        # token যেন log-এ না পড়ে
        print("request", urlparse(self.path).path, args[1] if len(args) > 1 else "")


if __name__ == "__main__":
    print("শুনছি: http://0.0.0.0:9100")
    ThreadingHTTPServer(("0.0.0.0", 9100), Handler).serve_forever()
