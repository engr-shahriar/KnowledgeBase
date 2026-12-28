"""mod_xml_curl-এর জন্য ছোট server: SIP user আসে SQLite থেকে, XML file থেকে নয়।

  python3 xmlcurl_server.py init 192.168.1.10   # domain; user 2001, 2002-এর password ছাপে
  python3 xmlcurl_server.py                     # 127.0.0.1:8090
"""
import hashlib
import secrets
import sqlite3
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
from xml.sax.saxutils import quoteattr as q

DB = "users.db"
NOT_FOUND = ('<document type="freeswitch/xml"><section name="result">'
             '<result status="not found"/></section></document>')


def db():
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS users(ext TEXT, domain TEXT, a1 TEXT, vm TEXT, "
              "toll TEXT, active INT DEFAULT 1, PRIMARY KEY(ext, domain))")
    return c


def directory(f):
    user, domain = f.get("user", ""), f.get("domain", "")
    row = db().execute("SELECT a1, vm, toll FROM users WHERE ext=? AND domain=? AND active=1",
                       (user, domain)).fetchone()
    if not row:
        return NOT_FOUND                    # তখন FreeSWITCH নিজের XML file দেখে
    a1, vm, toll = row
    dial = ("{^^:sip_invite_domain=${dialed_domain}:presence_id=${dialed_user}@${dialed_domain}}"
            "${sofia_contact(*/${dialed_user}@${dialed_domain})}")
    return f"""<document type="freeswitch/xml"><section name="directory">
 <domain name={q(domain)}><params><param name="dial-string" value={q(dial)}/></params>
 <groups><group name="default"><users><user id={q(user)}>
  <params><param name="a1-hash" value={q(a1)}/><param name="vm-password" value={q(vm)}/></params>
  <variables>
   <variable name="user_context" value="default"/><variable name="accountcode" value={q(user)}/>
   <variable name="toll_allow" value={q(toll)}/>
   <variable name="effective_caller_id_number" value={q(user)}/>
  </variables></user></users></group></groups></domain></section></document>"""


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
        f = {k: v[0] for k, v in parse_qs(raw).items()}
        body = directory(f) if f.get("section") == "directory" else NOT_FOUND
        print(f.get("section"), f.get("action", f.get("purpose", "-")), f.get("user", "-"),
              "পাওয়া গেছে" if body != NOT_FOUND else "নেই", flush=True)
        self.send_response(200)
        self.send_header("Content-Type", "text/xml")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *a):
        pass


if sys.argv[1:2] == ["init"]:
    domain = sys.argv[2]
    with db() as c:
        for ext in ("2001", "2002"):
            pw = secrets.token_hex(10)
            a1 = hashlib.md5(f"{ext}:{domain}:{pw}".encode()).hexdigest()
            c.execute("INSERT OR REPLACE INTO users VALUES(?,?,?,?,?,1)",
                      (ext, domain, a1, str(secrets.randbelow(9000) + 1000), "domestic"))
            print(ext, pw)
else:
    ThreadingHTTPServer(("127.0.0.1", 8090), H).serve_forever()
