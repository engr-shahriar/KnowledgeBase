#!/usr/bin/env python3
"""নমুনা API: /route বলে call কোথায় যাবে, /push মোবাইল জাগানোর ভান করে। চালানো: python3 api.py"""
import json, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

BLOCKED = {'666'}
on_push = None          # test.py এখানে নিজের function বসায়
hits = []


class H(BaseHTTPRequestHandler):
    def out(s, obj):
        b = json.dumps(obj).encode()
        s.send_response(200); s.send_header('Content-Type', 'application/json'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)

    def do_GET(s):
        q = {k: v[0] for k, v in parse_qs(urlparse(s.path).query).items()}; hits.append(q)
        if q.get('to') == '888': time.sleep(3)                       # ধীর API-র অভিনয়
        if q.get('to') in BLOCKED: return s.out({'action': 'deny'})
        s.out({'action': 'allow', 'dest': 'sip:172.30.0.11:5060'})

    def do_POST(s):
        d = json.loads(s.rfile.read(int(s.headers['Content-Length'])))
        print('PUSH →', d, flush=True); s.out({'sent': True})
        if on_push: on_push(d)

    def log_message(s, *a): pass


def serve(port=8090):
    return ThreadingHTTPServer(('0.0.0.0', port), H)


if __name__ == '__main__': serve().serve_forever()
