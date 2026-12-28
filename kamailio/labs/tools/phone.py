#!/usr/bin/env python3
"""ছোট একটা SIP ফোন, শেখার ও পরীক্ষার জন্য। বাইরের কোনো library লাগে না।

উদাহরণ (ua container-এর ভেতরে):
  phone.py --user 1002 --password pass1002 --answer                 # register করে call ধরার অপেক্ষা
  phone.py --user 1001 --password pass1001 --call 1002 --secs 3     # 1002-কে call, ৩ সেকেন্ড কথা
  phone.py --user 1001 --password pass1001 --message 1002 --text "hi"
"""
import argparse, hashlib, os, re, select, socket, ssl, struct, sys, threading, time

rnd = lambda n=8: os.urandom(n).hex()
md5 = lambda s: hashlib.md5(s.encode()).hexdigest()


class Msg:
    """একটা SIP message ভেঙে রাখা: প্রথম line, header-এর তালিকা, body"""
    def __init__(s, raw):
        head, _, s.body = raw.partition('\r\n\r\n')
        lines = head.split('\r\n')
        s.raw, s.first = raw, lines[0]
        s.h = [(k.strip().lower(), v.strip()) for k, _, v in (l.partition(':') for l in lines[1:])]
        s.code = int(s.first.split()[1]) if s.first.startswith('SIP/2.0') else 0
        s.method = s.get('cseq').split()[-1] if s.code else s.first.split()[0]

    def all(s, name): return [v for k, v in s.h if k == name]
    def get(s, name): return (s.all(name) or [''])[0]
    def uri(s, name):
        m = re.search(r'<([^>]+)>', s.get(name))
        return m[1] if m else s.get(name).split(';')[0]
    def tag(s, name):
        m = re.search(r';tag=([^;>\s]+)', s.get(name))
        return m[1] if m else ''


def hostport(uri, default=5060):
    m = re.search(r'sips?:(?:[^@;>]*@)?([\d.]+)(?::(\d+))?', uri)
    return m[1], int(m[2] or default)


class Phone:
    def __init__(s, user, password='', server='172.30.0.5', port=5060, domain=None, ip=None, lport=0,
                 contact_ip=None, tls=False, answer=None, ring=0.2, quiet=True):
        s.user, s.pw, s.server, s.port = user, password, server, port
        s.domain, s.tls, s.answer, s.ring, s.quiet = domain or server, tls, answer, ring, quiet
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); probe.connect((server, 9))
        s.ip = ip or probe.getsockname()[0]; probe.close()
        if tls:
            c = ssl._create_unverified_context()          # lab-এর নিজের বানানো certificate
            s.sock = c.wrap_socket(socket.create_connection((server, port), 5))
        else:
            s.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.sock.bind((s.ip, lport))
        s.lport = s.sock.getsockname()[1]
        s.cip = contact_ip or s.ip                        # আলাদা দিলে NAT-এর পেছনের ফোনের অভিনয়
        s.rtp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.rtp.bind((s.ip, 0))
        s.rtp_rx = s.rtp_tx = 0; s.rtp_to = None; s.rtp_from = None
        s.replies, s.requests, s.dialogs = [], [], {}
        s.cv = threading.Condition(); s.lock = threading.Lock(); s.alive = True; s.registered = False
        s.via_proto = 'TLS' if tls else 'UDP'
        threading.Thread(target=s._rx, daemon=True).start()
        threading.Thread(target=s._rtp_rx, daemon=True).start()

    # ---------- নিচের স্তর ----------
    def log(s, *a):
        if not s.quiet: print(f'[{s.user}]', *a, flush=True)

    def send(s, text, to=None):
        s.log('>>', text.split('\r\n')[0])
        if s.tls:
            with s.lock: s.sock.sendall(text.encode())    # এক TLS connection একসাথে দুই thread ছুঁতে পারে না
        else: s.sock.sendto(text.encode(), to or (s.server, s.port))

    def _rx(s):
        buf = b''
        while s.alive:
            try:
                if s.tls:
                    if not s.sock.pending() and not select.select([s.sock], [], [], 0.2)[0]: continue
                    with s.lock: data = s.sock.recv(65535)
                else: data = s.sock.recv(65535)
            except socket.timeout: continue
            except (OSError, ValueError): return
            if not s.tls: s._got(data); continue
            if not data: return
            buf += data
            while b'\r\n\r\n' in buf:
                head, rest = buf.split(b'\r\n\r\n', 1)
                n = int((re.search(rb'(?im)^(?:content-length|l)\s*:\s*(\d+)', head) or [0, 0])[1])
                if len(rest) < n: break
                s._got(head + b'\r\n\r\n' + rest[:n]); buf = rest[n:]

    def _got(s, data):
        if len(data) < 20: return                         # NAT keepalive
        m = Msg(data.decode(errors='replace'))
        s.log('<<', m.first)
        with s.cv:
            (s.replies if m.code else s.requests).append(m); s.cv.notify_all()
        if not m.code: threading.Thread(target=s._request, args=(m,), daemon=True).start()

    def _wait(s, where, test, secs):
        end = time.time() + secs
        with s.cv:
            while True:
                for m in where:
                    if test(m): return m
                left = end - time.time()
                if left <= 0: return None
                s.cv.wait(left)

    def wait_request(s, method, secs=5): return s._wait(s.requests, lambda m: m.method == method, secs)
    def contact(s): return f'<sip:{s.user}@{s.cip}:{s.lport}{";transport=tls" if s.tls else ""}>'

    def sdp(s):
        ip, port = s.cip, s.rtp.getsockname()[1]
        return (f'v=0\r\no=- 1 1 IN IP4 {ip}\r\ns=-\r\nc=IN IP4 {ip}\r\nt=0 0\r\n'
                f'm=audio {port} RTP/AVP 0\r\na=rtpmap:0 PCMU/8000\r\na=sendrecv\r\n')

    # ---------- request পাঠানো, দরকার হলে digest login সহ ----------
    def request(s, method, uri, to=None, body='', ctype='', extra=(), dlg=None, secs=8, cseq=None, callid=None):
        to = to or uri
        callid = dlg['id'] if dlg else callid or rnd()
        ftag = dlg['ltag'] if dlg else rnd(4)
        cseq = cseq or (dlg['cseq'] + 1 if dlg else 1)
        auth = ''
        for _ in range(2):
            branch = 'z9hG4bK' + rnd()
            h = [f'{method} {uri} SIP/2.0', f'Via: SIP/2.0/{s.via_proto} {s.cip}:{s.lport};branch={branch};rport',
                 'Max-Forwards: 70', f'From: <sip:{s.user}@{s.domain}>;tag={ftag}',
                 f'To: <{to}>' + (f';tag={dlg["rtag"]}' if dlg else ''), f'Call-ID: {callid}',
                 f'CSeq: {cseq} {method}', f'Contact: {s.contact()}', 'User-Agent: kamlab-phone']
            h += [f'Route: {r}' for r in (dlg['route'] if dlg else [])] + list(extra)
            if auth: h.append(auth)
            if body: h.append(f'Content-Type: {ctype}')
            text = '\r\n'.join(h + [f'Content-Length: {len(body.encode())}', '', body])
            nexthop = hostport((dlg['route'] or [uri])[0]) if dlg and not s.tls else None
            s.last = dict(uri=uri, branch=branch, callid=callid, cseq=cseq, ftag=ftag, to=to, hop=nexthop, extra=extra)
            s.send(text, nexthop)
            final = s._final(text, branch, nexthop, secs)
            if not final: return None
            if method == 'INVITE' and final.code >= 300: s._ack_error(final)
            if final.code in (401, 407) and s.pw and not auth:
                ch = final.get('www-authenticate') or final.get('proxy-authenticate')
                p = dict(re.findall(r'(\w+)="?([^",]+)"?', ch))
                ha = md5(f'{s.user}:{p["realm"]}:{s.pw}'); hb = md5(f'{method}:{uri}')
                name = 'Authorization' if final.code == 401 else 'Proxy-Authorization'
                auth = f'{name}: Digest username="{s.user}", realm="{p["realm"]}", nonce="{p["nonce"]}", uri="{uri}", algorithm=MD5'
                if 'qop' in p:
                    cn = rnd(4); r = md5(f'{ha}:{p["nonce"]}:00000001:{cn}:auth:{hb}')
                    auth += f', qop=auth, nc=00000001, cnonce="{cn}", response="{r}"'
                else: auth += f', response="{md5(ha + ":" + p["nonce"] + ":" + hb)}"'
                cseq += 1; continue
            if dlg: dlg['cseq'] = cseq
            return final

    def _final(s, text, branch, hop, secs):
        match = lambda m: branch in m.get('via')
        end, gap = time.time() + secs, 0.5
        while time.time() < end:
            m = s._wait(s.replies, lambda m: match(m) and m.code >= 200, min(gap, end - time.time()))
            if m: return m
            if not s.tls and not any(match(r) for r in s.replies): s.send(text, hop)   # UDP: উত্তর নেই, আবার পাঠাও
            gap = min(gap * 2, 4)

    def _ack_error(s, m):
        l = s.last
        s.send('\r\n'.join([f'ACK {l["uri"]} SIP/2.0', f'Via: SIP/2.0/{s.via_proto} {s.cip}:{s.lport};branch={l["branch"]};rport',
            'Max-Forwards: 70', f'From: {m.get("from")}', f'To: {m.get("to")}', f'Call-ID: {l["callid"]}',
            f'CSeq: {l["cseq"]} ACK', 'Content-Length: 0', '', '']), l['hop'])

    # ---------- ফোনের কাজ ----------
    def register(s, expires=300):
        r = s.request('REGISTER', f'sip:{s.domain}', f'sip:{s.user}@{s.domain}', secs=5,
                      extra=[f'Expires: {expires}', 'Allow: INVITE, ACK, CANCEL, BYE, MESSAGE, NOTIFY, OPTIONS'])
        s.registered = bool(r and r.code == 200 and expires)
        return r

    def message(s, to, text):
        return s.request('MESSAGE', f'sip:{to}@{s.domain}', body=text, ctype='text/plain')

    def call(s, to, secs=15, extra=()):
        uri = to if to.startswith('sip:') else f'sip:{to}@{s.domain}'
        m = s.request('INVITE', uri, body=s.sdp(), ctype='application/sdp', secs=secs, extra=extra)
        if m and m.code < 300:
            d = dict(id=m.get('call-id'), ltag=m.tag('from'), rtag=m.tag('to'), cseq=s.last['cseq'],
                     target=m.uri('contact'), to=s.last['to'], route=m.all('record-route')[::-1])
            s.dialogs[d['id']] = d; s.dlg = d
            hop = hostport((d['route'] or [d['target']])[0])
            s.send('\r\n'.join([f'ACK {d["target"]} SIP/2.0', f'Via: SIP/2.0/{s.via_proto} {s.cip}:{s.lport};branch=z9hG4bK{rnd()};rport',
                'Max-Forwards: 70', f'From: {m.get("from")}', f'To: {m.get("to")}', f'Call-ID: {d["id"]}',
                f'CSeq: {d["cseq"]} ACK', *[f'Route: {r}' for r in d['route']], 'Content-Length: 0', '', '']), hop)
            s._sdp_target(m.body)
        return m

    def cancel(s):
        l = s.last
        s.send('\r\n'.join([f'CANCEL {l["uri"]} SIP/2.0', f'Via: SIP/2.0/{s.via_proto} {s.cip}:{s.lport};branch={l["branch"]};rport',
            'Max-Forwards: 70', f'From: <sip:{s.user}@{s.domain}>;tag={l["ftag"]}', f'To: <{l["to"]}>', f'Call-ID: {l["callid"]}',
            f'CSeq: {l["cseq"]} CANCEL', 'Content-Length: 0', '', '']), l['hop'])

    def bye(s, d=None):
        d = d or s.dlg
        return s.request('BYE', d['target'], d['to'], dlg=d)

    def _reply(s, m, code, text, body='', extra=()):
        tag = '' if m.tag('to') or code == 100 else ';tag=' + md5(m.get('call-id') + s.user)[:8]
        h = [f'SIP/2.0 {code} {text}'] + [f'Via: {v}' for v in m.all('via')] + [f'Record-Route: {v}' for v in m.all('record-route')]
        h += [f'From: {m.get("from")}', f'To: {m.get("to")}{tag}', f'Call-ID: {m.get("call-id")}', f'CSeq: {m.get("cseq")}',
              f'Contact: {s.contact()}', *extra]
        if body: h.append('Content-Type: application/sdp')
        via = m.get('via'); host = re.search(r'received=([\d.]+)', via) or re.search(r' ([\d.]+)', via)
        port = re.search(r'rport=(\d+)', via) or re.search(r' [\d.]+:(\d+)', via)
        s.send('\r\n'.join(h + [f'Content-Length: {len(body)}', '', body]), (host[1], int(port[1]) if port else 5060))

    def _request(s, m):
        if m.method == 'ACK': return
        if m.method == 'INVITE':
            if m.tag('to'): return s._reply(m, 200, 'OK', s.sdp())
            if m.get('call-id') in s.dialogs: return
            d = dict(id=m.get('call-id'), ltag=md5(m.get('call-id') + s.user)[:8], rtag=m.tag('from'), cseq=100, target=m.uri('contact'),
                     to=m.uri('from'), route=m.all('record-route'))
            s.dialogs[d['id']] = s.dlg = d
            s._reply(m, 180, 'Ringing'); time.sleep(s.ring)
            if s.answer is None or d.get('dead'): return
            if s.answer != 200: s.dialogs.pop(d['id'], None); return s._reply(m, s.answer, 'Busy Here' if s.answer == 486 else 'Declined')
            s._sdp_target(m.body); s._reply(m, 200, 'OK', s.sdp()); return
        if m.method == 'CANCEL':
            d = s.dialogs.pop(m.get('call-id'), {}); d['dead'] = 1
            s._reply(m, 200, 'OK')
            inv = [r for r in s.requests if r.method == 'INVITE' and r.get('call-id') == m.get('call-id')]
            if inv: s._reply(inv[-1], 487, 'Request Terminated')
            return
        if m.method == 'BYE': s.dialogs.pop(m.get('call-id'), None); s.rtp_to = None
        s._reply(m, 200, 'OK')

    # ---------- কণ্ঠ (RTP, G.711 u-law নীরবতা) ----------
    def _sdp_target(s, body):
        ip = re.search(r'c=IN IP4 ([\d.]+)', body); port = re.search(r'm=audio (\d+)', body)
        if ip and port and int(port[1]): s.rtp_to = (ip[1], int(port[1])); threading.Thread(target=s._rtp_tx, daemon=True).start()

    def _rtp_tx(s):
        seq = 0
        while s.rtp_to and s.alive:
            pkt = struct.pack('!BBHII', 0x80, 0, seq & 0xffff, seq * 160, 0x1234) + b'\xff' * 160
            try: s.rtp.sendto(pkt, s.rtp_to)
            except (OSError, TypeError): return
            s.rtp_tx += 1; seq += 1; time.sleep(0.02)

    def _rtp_rx(s):
        while s.alive:
            try: _, s.rtp_from = s.rtp.recvfrom(2048)
            except OSError: return
            s.rtp_rx += 1

    def close(s):
        if s.registered: s.register(0)                    # যাওয়ার আগে নাম কাটানো, নইলে মরা ঠিকানায় call যাবে
        s.alive = False; s.rtp_to = None
        for k in (s.sock, s.rtp):
            try: k.shutdown(socket.SHUT_RDWR)
            except OSError: pass
            k.close()


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for n, d in dict(user='1001', password='', server='172.30.0.5', domain='lab.test', call='', message='', text='hello', contact_ip='').items():
        a.add_argument('--' + n.replace('_', '-'), default=d)
    a.add_argument('--port', type=int, default=0); a.add_argument('--secs', type=int, default=5)
    a.add_argument('--tls', action='store_true'); a.add_argument('--answer', action='store_true')
    a.add_argument('--busy', action='store_true', help='call এলে 486'); a.add_argument('--no-register', action='store_true')
    o = a.parse_args()
    p = Phone(o.user, o.password, o.server, o.port or (5061 if o.tls else 5060), o.domain, contact_ip=o.contact_ip or None,
              tls=o.tls, answer=486 if o.busy else 200, quiet=False)
    code = 0
    if not o.no_register:
        r = p.register(); print('REGISTER:', r.first if r else 'উত্তর নেই')
    if o.message: r = p.message(o.message, o.text); print('MESSAGE:', r.first if r else 'উত্তর নেই')
    if o.call:
        r = p.call(o.call); print('CALL:', r.first if r else 'উত্তর নেই')
        if r and r.code == 200:
            time.sleep(o.secs); print('BYE:', p.bye().first)
            print(f'কণ্ঠ: পাঠানো {p.rtp_tx}, পাওয়া {p.rtp_rx} packet'); code = 0 if p.rtp_rx else 2
        else: code = 1
    elif o.answer or o.busy:
        print('অপেক্ষা করছি, বন্ধ করতে Ctrl+C')
        try:
            while True: time.sleep(1)
        except KeyboardInterrupt: pass
    p.close(); sys.exit(code)
