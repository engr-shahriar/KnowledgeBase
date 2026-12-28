"""ছোট demo app: পুরনো VM-এর web application-এর জায়গায়।"""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import psycopg2


def connect():
    with open(os.environ["DB_PASSWORD_FILE"]) as f:
        password = f.read().strip()
    return psycopg2.connect(host=os.environ["DB_HOST"], dbname=os.environ["DB_NAME"],
                            user=os.environ["DB_USER"], password=password,
                            connect_timeout=3)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            return self.reply(200, "ok\n")
        try:
            conn = connect()
            try:
                with conn, conn.cursor() as cur:
                    cur.execute("UPDATE visits SET n = n + 1 RETURNING n")
                    n = cur.fetchone()[0]
            finally:
                conn.close()
            self.reply(200, f"Visit number {n}\n")
        except psycopg2.Error as e:
            print("db error:", e, flush=True)
            self.reply(503, "database unavailable\n")

    def reply(self, code, text):
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(text.encode())


ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
