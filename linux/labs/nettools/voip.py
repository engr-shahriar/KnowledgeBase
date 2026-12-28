#!/usr/bin/env python3
"""voip.py: শেখার জন্য ছোট্ট SIP + RTP (আসল PBX নয়, production-এ চালাবেন না)।

  voip.py pbx  203.0.113.10                    PBX: REGISTER, OPTIONS, INVITE-এর উত্তর দেয়
  voip.py call 192.168.10.51 203.0.113.10      ফোন: register, call, কণ্ঠ, DTMF, BYE

call-এর option:
  --to 600         কাকে call (404 = নেই, 486 = ব্যস্ত, বাকি সব ধরে)
  --secs 5         কত সেকেন্ড কথা
  --dtmf 12        কোন key চাপবে
  --sdp-ip IP      SDP-তে ইচ্ছা করে অন্য IP (NAT-এর ভুলের নকল)
  --big            INVITE-কে ১৫০০ byte-এর বড় করে (fragmentation দেখতে)
"""
import argparse, hashlib, math, random, re, socket, struct, threading, time

USER, PASSWORD, REALM = "1001", "lab-only", "netlab"      # শুধু এই lab-এর জন্য


def ulaw(s):
    sign, s = (0x80, -s) if s < 0 else (0, s)
    s = min(s, 32635) + 132
    exp = s.bit_length() - 8
    return ~(sign | exp << 4 | (s >> (exp + 3)) & 15) & 255


def tone(freq):                                            # ১ সেকেন্ডের সুর, G.711 ulaw
    return bytes(ulaw(int(9000 * math.sin(2 * math.pi * freq * i / 8000))) for i in range(8000))


def udp(ip, port, dscp):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_TOS, dscp << 2)
    s.setsockopt(socket.IPPROTO_IP, 10, 0)                 # IP_MTU_DISCOVER=DONT: বড় হলে টুকরো হবে
    s.bind((ip, port))
    return s


class Rtp:
    """প্রতি ২০ ms-এ একটা packet পাঠায়, কয়টা এল গোনে।"""
    def __init__(self, ip, port, freq):
        self.sock, self.freq, self.got, self.sent = udp(ip, port, 46), freq, 0, 0   # 46 = EF
        self.on = True
        self.sock.settimeout(0.2)
        threading.Thread(target=self._recv, daemon=True).start()

    def _recv(self):
        while self.on:
            try:
                self.sock.recv(2048)
                self.got += 1
            except OSError:
                pass

    def run(self, dest, secs, dtmf=""):
        audio, ssrc = tone(self.freq), random.getrandbits(32)
        seq, ts, start = random.randrange(30000), random.getrandbits(30), time.time()
        keys = {50 + 25 * i: k for i, k in enumerate(dtmf)}                 # ১ সেকেন্ড পর থেকে
        event = None
        for n in range(int(secs * 50)):
            if not self.on:
                break
            if n in keys:
                event = (n, "0123456789*#".index(keys[n]), ts)
            if event and n - event[0] < 8:                                  # RFC 4733: শেষ ৩টায় E bit
                k = n - event[0]
                pt, t = 101 | (0x80 if k == 0 else 0), event[2]
                body = struct.pack("!BBH", event[1], (0x80 if k >= 5 else 0) | 10, 160 * min(k + 1, 6))
            else:
                pt, t, o = 0 | (0x80 if n == 0 else 0), ts, n * 160 % 8000
                body = audio[o:o + 160]
            try:
                self.sock.sendto(struct.pack("!BBHII", 0x80, pt, seq & 0xFFFF, t, ssrc) + body, dest)
                self.sent += 1
            except OSError:
                pass                                                        # ICMP error এলেও চালিয়ে যাও
            seq, ts = seq + 1, (ts + 160) & 0xFFFFFFFF
            time.sleep(max(0, start + (n + 1) * 0.02 - time.time()))


def sdp(ip, port):
    return (f"v=0\r\no=- 1 1 IN IP4 {ip}\r\ns=lab\r\nc=IN IP4 {ip}\r\nt=0 0\r\nm=audio {port} RTP/AVP 0 101\r\n"
            "a=rtpmap:0 PCMU/8000\r\na=rtpmap:101 telephone-event/8000\r\na=fmtp:101 0-15\r\na=ptime:20\r\na=sendrecv\r\n")


def media(msg):
    return re.search(r"c=IN IP4 (\S+)", msg)[1], int(re.search(r"m=audio (\d+)", msg)[1])


def head(msg, name):
    m = re.search(rf"^{name}: *(.*?)\r$", msg, re.M | re.I)
    return m[1] if m else ""


def digest(method, uri, nonce):
    h = lambda x: hashlib.md5(x.encode()).hexdigest()
    return h(f"{h(f'{USER}:{REALM}:{PASSWORD}')}:{nonce}:{h(f'{method}:{uri}')}")


def pbx(ip):
    s, calls, port = udp(ip, 5060, 24), {}, 14000                           # 24 = CS3
    print(f"PBX {ip}:5060 চালু", flush=True)

    def reply(msg, addr, line, extra="", body=""):
        to = head(msg, "To") + ("" if "tag=" in head(msg, "To") or line.startswith("100") else ";tag=pbx1")
        s.sendto((f"SIP/2.0 {line}\r\nVia: {head(msg, 'Via')}\r\nFrom: {head(msg, 'From')}\r\nTo: {to}\r\n"
                  f"Call-ID: {head(msg, 'Call-ID')}\r\nCSeq: {head(msg, 'CSeq')}\r\nServer: netlab-pbx\r\n{extra}"
                  + ("Content-Type: application/sdp\r\n" if body else "")
                  + f"Content-Length: {len(body)}\r\n\r\n{body}").encode(), addr)

    def answer(msg, addr, rtp, rport):
        time.sleep(1)                                                       # ১ সেকেন্ড ring
        reply(msg, addr, "200 OK", f"Contact: <sip:{ip}:5060>\r\n", sdp(ip, rport))
        rtp.run(media(msg), 3600)

    while True:
        try:
            data, addr = s.recvfrom(65535)
        except OSError:
            continue
        msg = data.decode(errors="replace")
        method, uri = (msg.split(" ", 2) + ["", ""])[:2]
        cid = head(msg, "Call-ID")
        if method == "OPTIONS":
            reply(msg, addr, "200 OK")
        elif method == "REGISTER":
            nonce = hashlib.md5(cid.encode()).hexdigest()[:16]
            if digest(method, uri, nonce) in msg:
                reply(msg, addr, "200 OK", f"Contact: {head(msg, 'Contact')};expires=3600\r\n")
            else:
                reply(msg, addr, "401 Unauthorized",
                      f'WWW-Authenticate: Digest realm="{REALM}", nonce="{nonce}", algorithm=MD5\r\n')
        elif method == "INVITE" and cid not in calls:
            reply(msg, addr, "100 Trying")
            if "sip:404@" in uri:
                reply(msg, addr, "404 Not Found")
            elif "sip:486@" in uri:
                reply(msg, addr, "486 Busy Here")
            else:
                reply(msg, addr, "180 Ringing")
                calls[cid], rport = Rtp(ip, port, 440), port
                port = port + 2 if port < 14100 else 14000
                threading.Thread(target=answer, args=(msg, addr, calls[cid], rport), daemon=True).start()
        elif method == "BYE":
            reply(msg, addr, "200 OK")
            rtp = calls.pop(cid, None)
            if rtp:
                rtp.on = False
                print(f"PBX: call শেষ, পাঠিয়েছি {rtp.sent}, পেয়েছি {rtp.got} RTP", flush=True)
                time.sleep(0.3)
                rtp.sock.close()


def call(a):
    s, cid, cseq = udp(a.ip, 5060, 24), f"{random.getrandbits(32):08x}@{a.ip}", 0
    s.connect((a.pbx, 5060))                                                # connect: ICMP error ধরা পড়ে

    def build(method, uri, to, extra="", body=""):
        return (f"{method} {uri} SIP/2.0\r\nVia: SIP/2.0/UDP {a.ip}:5060;branch=z9hG4bK{random.getrandbits(40):x};rport\r\n"
                f"Max-Forwards: 70\r\nFrom: <sip:{USER}@{a.pbx}>;tag=ph1\r\nTo: {to}\r\nCall-ID: {cid}\r\n"
                f"CSeq: {cseq} {method}\r\nContact: <sip:{USER}@{a.ip}:5060>\r\nUser-Agent: netlab-phone\r\n{extra}"
                + ("Content-Type: application/sdp\r\n" if body else "")
                + f"Content-Length: {len(body)}\r\n\r\n{body}")

    def ask(msg):
        """SIP Timer A: উত্তর না এলে 0.5, 1, 2, 4 সেকেন্ড পর আবার পাঠাও।"""
        got = False
        for wait in (0.5, 1, 2, 4):
            if not got:
                try:
                    s.send(msg.encode())
                except OSError as e:
                    print("  ICMP error:", e.strerror)
            end = time.time() + wait
            while time.time() < end:
                s.settimeout(max(0.01, end - time.time()))
                try:
                    r = s.recv(65535).decode()
                except socket.timeout:
                    break
                except OSError as e:
                    print("  ICMP error:", e.strerror)
                    continue
                print("  <--", r.split("\r\n")[0])
                got = True
                if not r.startswith("SIP/2.0 1"):
                    return r
        print("  উত্তর নেই (timeout)")
        raise SystemExit(1)

    reg, me = f"sip:{a.pbx}", f"<sip:{USER}@{a.pbx}>"
    cseq += 1
    print("--> REGISTER")
    r = ask(build("REGISTER", reg, me))
    nonce = re.search(r'nonce="(\w+)"', r)[1]
    cseq += 1
    print("--> REGISTER (password সহ)")
    ask(build("REGISTER", reg, me, f'Authorization: Digest username="{USER}", realm="{REALM}", nonce="{nonce}", '
              f'uri="{reg}", response="{digest("REGISTER", reg, nonce)}", algorithm=MD5\r\n'))
    cid, cseq = f"{random.getrandbits(32):08x}@{a.ip}", cseq + 1
    uri = f"sip:{a.to}@{a.pbx}"
    pad = "".join(f"X-Padding-{i}: {'x' * 100}\r\n" for i in range(12)) if a.big else ""
    rtp = Rtp(a.ip, 11800, 700)
    msg = build("INVITE", uri, f"<{uri}>", pad, sdp(a.sdp_ip or a.ip, 11800))
    print(f"--> INVITE {a.to} ({len(msg)} byte)")
    r = ask(msg)
    s.send(build("ACK", uri, head(r, "To")).encode())
    if not r.startswith("SIP/2.0 200"):
        return
    rtp.run(media(r), a.secs, a.dtmf)
    cseq += 1
    print("--> BYE")
    ask(build("BYE", uri, head(r, "To")))
    print(f"ফোন: পাঠিয়েছি {rtp.sent}, পেয়েছি {rtp.got} RTP")


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = p.add_subparsers(dest="mode", required=True)
sub.add_parser("pbx").add_argument("ip")
c = sub.add_parser("call")
c.add_argument("ip")
c.add_argument("pbx")
c.add_argument("--to", default="600")
c.add_argument("--secs", type=float, default=5)
c.add_argument("--dtmf", default="")
c.add_argument("--sdp-ip")
c.add_argument("--big", action="store_true")
args = p.parse_args()
try:
    pbx(args.ip) if args.mode == "pbx" else call(args)
except KeyboardInterrupt:
    pass
