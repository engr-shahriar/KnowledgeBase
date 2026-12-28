#!/usr/bin/env python3
"""প্রতিটা module-এর config সত্যিই কাজ করে কি না: আসল register, call আর কণ্ঠ দিয়ে।
চালানো: ./lab.sh use 07 && ./lab.sh test 07"""
import os, re, subprocess, sys, time
sys.path.insert(0, '/lab/tools')
from phone import Phone

KAM, D = '172.30.0.5', 'lab.test'
ok = bad = 0
phones = []


def check(name, cond, got=''):
    global ok, bad
    ok += bool(cond); bad += not cond
    print(('✅ ' if cond else '❌ ') + name + (f'   [{got}]' if got != '' else ''), flush=True)


def ph(user, pw=True, **k):
    k.setdefault('domain', D); k.setdefault('answer', 200)
    p = Phone(user, ('pass' + user) if pw is True else (pw or ''), k.pop('server', KAM), **k); phones.append(p)
    return p


def on(user, **k):
    p = ph(user, **k); r = p.register(); p.reg = r.code if r else 0; return p


def code(r): return r.code if r else 0
def sql(q):
    return subprocess.run(['mariadb', '-h172.30.0.8', '-ukamailio', '-pkamailiorw', '-N', 'kamailio', '-e', q], capture_output=True, text=True).stdout.strip()


def talk(a, to, secs=1.0, **k):
    """call, একটু কথা, BYE। ফেরত: (code, BYE-এর code, পাওয়া RTP, কে ধরল)"""
    r = a.call(to, **k)
    if code(r) != 200: return code(r), 0, 0, ''
    time.sleep(secs); b = a.bye()
    return 200, code(b), a.rtp_rx, r.get('server')


def t05():
    p = ph('1001')
    r = p.request('OPTIONS', f'sip:{KAM}'); check('OPTIONS-এ 200', code(r) == 200, r.first)
    r = p.register(); check('REGISTER-এ 404', code(r) == 404, r.first)


def t06():
    p = ph('1001')
    for n, want in (('700', 'Total'), ('701', 'Count 3 2 1'), ('01712345678', 'Now 8801712345678'), ('55', 'No extension 55'), ('123456', 'Incomplete')):
        r = p.message(n, 'x'); check(f'{n} → {want}', want in r.first, r.first)


def t07():
    a, b = on('1001', pw=False), on('1002', pw=False)
    check('দুই ফোন register', a.reg == b.reg == 200)
    r = talk(a, '1002'); check('1001 → 1002, BYE সহ', r[:2] == (200, 200), r); check('কণ্ঠ দুই দিকে', a.rtp_rx > 30 and b.rtp_rx > 30, (a.rtp_rx, b.rtp_rx))
    check('যে নেই: 404', code(a.call('1099')) == 404)


def t08():
    a, b1, b2 = on('1001', pw=False), on('1002', pw=False), on('1002', pw=False, ring=2)
    r = talk(a, '1002'); check('একই নম্বরে দুই ফোন, একটা ধরল', r[:2] == (200, 200), r)
    check('অন্যটা CANCEL পেল', b2.wait_request('CANCEL', 3) is not None)
    for x in (b1, b2): x.register(0); x.close()
    c = on('1002', pw=False, answer=486); r = talk(a, '1002'); check('ব্যস্ত → voicemail (pbx1)', r[3] == 'pbx1', r); c.register(0); c.close()
    a.register(0)
    s1, s2, z = on('1001', pw=False, answer=None), on('1002', pw=False), on('1003', pw=False)
    t = time.time(); r = talk(z, '300'); check('300: 1001 চুপ, 1002 ধরল', r[:2] == (200, 200) and s2.wait_request('INVITE', 1) is not None, f'{r} {time.time() - t:.1f}s')


def t09():
    check('ভুল password: 401', on('1001', pw='wrong').reg == 401)
    a, b = on('1001'), on('1002'); check('ঠিক password: 200', a.reg == b.reg == 200)
    r = talk(a, '1002'); check('login করে call', r[:2] == (200, 200), r)
    inv = b.wait_request('INVITE', 1); check('password-এর header সামনে যায়নি', not inv.get('proxy-authorization'))
    x = ph('1003', domain='evil.test'); r = x.request('INVITE', 'sip:123@other.test', body=x.sdp(), ctype='application/sdp'); check('open relay নয়: 403', code(r) == 403, r.first)


def t10():
    for u in ('2001', '2002'): subprocess.run(['kamctl', 'add', u, 'pass' + u], capture_output=True)
    a, b = on('2001'), on('2002'); check('kamctl add করা user register', a.reg == b.reg == 200, (a.reg, b.reg)); r = talk(a, '2002'); check('call', r[:2] == (200, 200), r)


def t11():
    a = on('1001', contact_ip='192.168.1.7'); b = on('1002', contact_ip='10.99.0.3')
    check('নকল private ঠিকানা নিয়েও register', a.reg == b.reg == 200)
    r = talk(a, '1002', 1.5); check('call ও BYE', r[:2] == (200, 200), r)
    check('দুই দিকে কণ্ঠ', a.rtp_rx > 40 and b.rtp_rx > 40, (a.rtp_rx, b.rtp_rx))
    check('কণ্ঠ এলো rtpengine থেকে', a.rtp_from and a.rtp_from[0] == '172.30.0.7', a.rtp_from)


def t13():
    a = on('1001'); got = [talk(a, f'70{i}', .1) for i in range(4)]
    check('৪টা call সফল', all(g[0] == 200 for g in got), [g[3] for g in got])
    hold = [ph('1001') for _ in range(4)]; who = [h.call('800').get('server') for h in hold]
    check('একসাথে ৪ call: ২+২ ভাগ', sorted(who) == ['pbx1', 'pbx1', 'pbx2', 'pbx2'], who)
    [h.bye() for h in hold]


def t13b():
    a = on('1001'); t = time.time(); got = [talk(a, f'70{i}', .1) for i in range(4)]
    check('pbx1 বন্ধ, তবু সব call সফল', all(g[0] == 200 and g[3] == 'pbx2' for g in got), f'{[g[3] for g in got]} {time.time() - t:.1f}s')


def t14():
    a = on('1001')
    for n in ('01712345678', '008801712345678', '+8801712345678'):
        t = time.time(); r = talk(a, n, .2); check(f'{n}: মৃত provider পেরিয়ে ভালোটায়', r[0] == 200 and r[3] == 'provider', f'{r} {time.time() - t:.1f}s')
    r = talk(a, '0015551234567', .2); check('password চাওয়া provider: uac_auth', r[:2] == (200, 200) and r[3] == 'provider', r)
    check('রাস্তা নেই এমন নম্বর: 503', code(a.call('0044123456789')) == 503)
    check('আবোলতাবোল: 484', code(a.call('99')) == 484)


def t14b():
    """provider আমাদের login করা trunk-এ call পাঠায় (lab.sh trunk-test চালায়)"""
    a = on('1001'); open('/lab/.go', 'w').close(); check('provider → 1001', a.wait_request('BYE', 15) is not None, a.rtp_rx)


def t15():
    a, b = on('1001'), on('1002'); r = talk(a, '1002'); check('ভালো user-এর call চলে', r[:2] == (200, 200), r)
    inv = b.wait_request('INVITE', 1); check('ভেতরের IP লুকানো', '172.30.0.5' not in inv.get('contact') and '192.0.2.1' in inv.get('contact'), inv.get('contact'))
    check('satellite নম্বর: 403', code(a.call('0088216123456')) == 403)


def t15x():
    """attacker container থেকে চালাতে হয়"""
    x = ph('1001', pw='guess'); codes = [code(x.request('REGISTER', f'sip:{D}', f'sip:1001@{D}', secs=1.5)) for _ in range(7)]
    check('৫ বার ভুলের পর নীরবতা', codes[:4] == [401] * 4 and codes[-1] == 0, codes)


def t16():
    a, b = on('1001', tls=True, port=5061), on('1002')
    check('TLS ও UDP ফোন register', a.reg == b.reg == 200)
    r = talk(a, '1002'); check('TLS → UDP', r[:2] == (200, 200), r); r = talk(b, '1001'); check('UDP → TLS', r[:2] == (200, 200), r)


def t18():
    a, b = on('1001'), on('1002'); q0 = int(sql('select count(*) from acc_cdrs') or 0)
    r = talk(a, '1002', 2); check('call', r[:2] == (200, 200), r); time.sleep(.5)
    row = sql('select src_user,dst_user,duration from acc_cdrs order by id desc limit 1'); check('CDR লেখা হলো', int(sql('select count(*) from acc_cdrs')) == q0 + 1 and row.startswith('1001\t1002\t') and 1.9 < float(row.split()[2]) < 2.5, row)
    m0 = int(sql('select count(*) from missed_calls') or 0); b.answer = 486; check('ব্যস্ত', code(a.call('1002')) == 486); time.sleep(.3)
    check('missed_calls-এ উঠল', int(sql('select count(*) from missed_calls')) == m0 + 1); b.answer = 200
    h = [ph('1001') for _ in range(3)]; c = [code(x.call('800')) for x in h]; check('২ line-এর সীমা', c == [200, 200, 486], c); [x.bye() for x in h[:2]]
    x = ph('1001'); r = x.call('777'); t = time.time(); m = x.wait_request('BYE', 6); check('২ s-এ Kamailio নিজে কাটল', m is not None, f'{time.time() - t:.1f}s')


def t20():
    a, b, w = on('1001'), on('1002', ring=1.5), on('1003')
    r = w.request('SUBSCRIBE', f'sip:1002@{D}', extra=['Event: dialog', 'Accept: application/dialog-info+xml', 'Expires: 600']); check('SUBSCRIBE', code(r) in (200, 202), r.first if r else '')
    r = talk(a, '1002', 1.5); time.sleep(1.5)
    st = [s for m in w.requests if m.method == 'NOTIFY' for s in re.findall(r'<state[^>]*>(\w+)<', m.body)]
    check('আলো: early → confirmed → terminated', [x for x in ('early', 'confirmed', 'terminated') if x in st] == ['early', 'confirmed', 'terminated'], st)


def t21():
    import api, threading
    a = on('1001'); b = on('1004'); b.register(0); sql('delete from silo')
    r = a.message('1004', 'offline hello'); check('offline message: 202', code(r) == 202, r.first)
    b.register(); m = b.wait_request('MESSAGE', 5); check('ফিরে এসে পেল', m and 'offline hello' in m.body, m.body[-40:] if m else ''); b.register(0); b.close()
    woke = []
    def wake(d): time.sleep(.5); p = ph('1002'); woke.append(p); p.register()
    z = on('1002'); z.register(0); z.close()
    api.on_push = wake; threading.Thread(target=api.serve().serve_forever, daemon=True).start()
    t = time.time(); r = talk(a, '1002', 1); check('ঘুমন্ত ফোন জেগে call ধরল', r[:2] == (200, 200) and woke, f'{r} {time.time() - t:.1f}s')
    api.on_push = None; t = time.time(); r = a.call('1003', secs=12); check('কেউ না জাগলে সময় শেষে শেষ', code(r) in (408, 480), f'{code(r)} {time.time() - t:.1f}s')


def t22():
    a, b = on('1001'), on('1002'); r = talk(a, '1002', .3, extra=['X-Lab-Customer: fake', 'P-Asserted-Identity: <sip:999@evil>']); check('call ও BYE', r[:2] == (200, 200), r)
    m = b.wait_request('INVITE', 1); check('From বদলেছে', '8809600000001' in m.get('from'), m.get('from'))
    check('নকল header বাদ, আসলটা বসল', m.all('x-lab-customer') == ['1001'] and len(m.all('p-asserted-identity')) == 1, m.all('x-lab-customer') + m.all('p-asserted-identity'))
    check('SDP-র line মুছল', 'sendrecv' not in m.body and int(m.get('content-length')) == len(m.body)); check('caller-এর কাছে From আগের মতোই', '1001' in a.replies[-1].get('from'), a.replies[-1].get('from'))


def t23():
    import api, threading
    threading.Thread(target=api.serve().serve_forever, daemon=True).start(); a = on('1001')
    r = talk(a, '500', .2); check('API বলল pbx1', r[3] == 'pbx1', r)
    r = talk(a, '500', .2); check('দ্বিতীয়বার API লাগেনি', r[3] == 'pbx1' and len([h for h in api.hits if h['to'] == '500']) == 1)
    check('API না বললে 403', code(a.call('666')) == 403)
    t = time.time(); r = talk(a, '888', .2); check('API ধীর: default pbx2', r[3] == 'pbx2', f'{r} {time.time() - t:.1f}s')


def t24():
    import json, urllib.request as u
    a, b = on('1001'), on('1002'); talk(a, '1002', .2); a.call('1099'); time.sleep(.3)
    g = lambda p, d=None: u.urlopen(u.Request(f'http://{KAM}:8080{p}', d, {'Content-Type': 'application/json'}), timeout=5).read().decode()
    m = g('/metrics'); check('নিজের metric', 'call_result{code="200"}' in m and 'call_result{code="404"}' in m, [l for l in m.split('\n') if l.startswith(('kamailio_call', 'call_', 'reg', 'kamailio_reg'))][:4])
    j = json.loads(g('/RPC', b'{"jsonrpc":"2.0","method":"core.version","id":1}')); check('JSON-RPC', 'kamailio 6' in j['result'], j['result'][:40])


def t25():
    a, b = on('1001'), on('1002'); check('register (script থেকে)', a.reg == b.reg == 200)
    r = talk(a, '1002', .5); check('call ও BYE', r[:2] == (200, 200), r); r = talk(a, '700', .3); check('ফোন নেই → pbx1', r[3] == 'pbx1', r)
    check('ভুল password: 401', on('1003', pw='x').reg == 401)


def t26():
    b = on('1002', server='172.30.0.6'); a = on('1001'); time.sleep(.5)
    check('1002 register করেছে kam2-তে', b.reg == 200); r = talk(a, '1002', .5); check('kam1 দিয়ে call, 1002-কে পেল', r[:2] == (200, 200), r)


def t26b():
    """VIP দিয়ে, মাঝখানে kam1 মেরে ফেলে (lab.sh ha-test চালায়)"""
    a, b = on('1001', server='172.30.0.10'), on('1002', server='172.30.0.10'); check('VIP-তে register', a.reg == b.reg == 200)
    r = talk(a, '1002', .3); check('kam1 দিয়ে call', r[:2] == (200, 200), r)
    open('/lab/.kill', 'w').close(); time.sleep(.7); t = time.time()           # lab.sh এটা দেখে kam1 মারে
    while code(a.request('OPTIONS', 'sip:172.30.0.10', secs=.5)) != 200 and time.time() - t < 20: pass
    check('VIP সরল', time.time() - t < 20, f'{time.time() - t:.1f}s'); r = talk(a, '1002', .3); check('আবার register না করেই call চলল', r[:2] == (200, 200), r)


def t29():
    x = ph('5550001', pw=False); check('অচেনা IP: নীরবতা', x.request('INVITE', f'sip:100@{KAM}', body=x.sdp(), ctype='application/sdp', secs=2) is None)


def t29b():
    """provider container থেকে: provider → SBC → PBX"""
    p = ph('8801700000001', pw=False, server=KAM); r = talk(p, '09600000001', 1); check('provider → PBX, কণ্ঠ সহ', r[0] == r[1] == 200 and r[2] > 30, r)
    m = p.replies[-1]; one = [x for x in p.replies if x.code == 200 and 'INVITE' in x.get('cseq')][0]
    leak = [l for l in one.raw.split('\r\n') if '172.30.0.11' in l or '172.30.0.12' in l]; check('PBX-এর IP কোথাও নেই', not leak, leak)
    check('কণ্ঠ rtpengine হয়ে', p.rtp_from[0] == '172.30.0.7', p.rtp_from)


def t29c():
    """pbx1 container থেকে: PBX → SBC → provider"""
    p = ph('100', pw=False, server=KAM); r = talk(p, '8801712345678', 1); check('PBX → provider, কণ্ঠ সহ', r[0] == r[1] == 200 and r[2] > 30 and r[3] == 'provider', r)


def t30():
    P = lambda u, d, p: Phone(u, p, KAM, domain=d, answer=200)
    r1, r2, b1, b2 = P('100', 'red.test', 'redpass'), P('101', 'red.test', 'redpass'), P('100', 'blue.test', 'bluepass'), P('101', 'blue.test', 'bluepass')
    check('৪ জন register', all(code(p.register()) == 200 for p in (r1, r2, b1, b2))); phones.extend((r1, r2, b1, b2))
    r = talk(r1, '101', .3); check('red 100 → red 101', r[0] == 200 and r2.wait_request('INVITE', 1) and not b2.requests, r)
    r = talk(b1, '101', .3); check('blue 100 → blue 101', r[0] == 200 and b2.wait_request('INVITE', 1), r)
    check('red → blue: 403', code(r1.call('sip:101@blue.test')) == 403)


if __name__ != '__main__': pass

if __name__ == '__main__':
    n = sys.argv[1] if len(sys.argv) > 1 else ''
    if 't' + n not in globals(): sys.exit('পরীক্ষা আছে: ' + ' '.join(sorted(k[1:] for k in globals() if re.fullmatch(r't\d\d\w?', k))))
    try: globals()['t' + n]()
    finally: [p.close() for p in phones if p.alive]
    print(f'\nপাস {ok}, ফেল {bad}', flush=True); os._exit(bad > 0)
