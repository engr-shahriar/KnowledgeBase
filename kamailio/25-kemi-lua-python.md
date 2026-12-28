# Module 25: KEMI: routing লিখুন Lua বা Python-এ

[⬅ পূর্ববর্তী: নজরদারি](24-monitoring.md) | [Course home](README.md) | [পরবর্তী: High Availability ➡](26-ha.md)

**Level:** Expert · **সময়:** ৫ ঘণ্টা

---

## 25.1 দুই ভাষা, একই ইঞ্জিন

![KEMI-র গঠন](images/kemi.svg)

এতদিন routing লিখেছি Kamailio-র নিজের ভাষায়। **KEMI** দিয়ে `loadmodule` ও `modparam` একই থাকে, শুধু `request_route`-এর যুক্তি অন্য ভাষায়।

| | নিজের ভাষা | KEMI (Lua, Python...) |
|---|---|---|
| শেখা | নতুন ভাষা | চেনা ভাষা |
| গতি | সবচেয়ে বেশি | Lua খুব কাছাকাছি |
| বদলের পর | Restart | ⭐ Reload, call কাটে না |
| Library | নেই | আছে (সাবধানে) |
| Loop, table, JSON | কষ্ট | সহজ |
| উদাহরণ internet-এ | অনেক | কম |

| ভাষা | Module | কথা |
|---|---|---|
| **Lua** | `app_lua` | ⭐ হালকা, দ্রুত, সবচেয়ে বেশি ব্যবহৃত |
| Python 3 | `app_python3s` | পরিচিত, একটা interpreter সবার জন্য |
| Python 3 | `app_python3` | আগেরটা, 6.0 থেকে পুরনো ধরনের function বাদ |
| JavaScript | `app_jsdt` | |
| Ruby | `app_ruby` | |

---

## 25.2 Lua

Setting, `cfg/25-kemi-lua.cfg`:

```cfg
#!KAMAILIO
# KEMI: module ও setting এখানে, routing-এর যুক্তি Lua-তে
include_file "common/base.cfg"
loadmodule "kemix.so"            # KSR.kx: From, User-Agent, IP-র মতো তথ্য
loadmodule "usrloc.so"
loadmodule "registrar.so"
modparam("usrloc", "preload", "location")   # ⭐ KEMI-তে লাগবেই, নইলে "domain [location] not found"
loadmodule "auth.so"
loadmodule "auth_db.so"
modparam("auth_db", "db_url", DBURL)
modparam("auth_db", "calculate_ha1", 0)
modparam("auth_db", "password_column", "ha1")
modparam("auth_db", "load_credentials", "")
loadmodule "app_lua.so"
modparam("app_lua", "reload", 1)
modparam("app_lua", "load", "/lab/cfg/kemi.lua")
cfgengine "lua"
```

যুক্তি, `cfg/kemi.lua`:

```lua
-- Kamailio-র routing, Lua-তে। বদলে `kamcmd app_lua.reload` দিলেই চলে, restart লাগে না।
-- নিয়ম: KSR.<module>.<function>(), সফল হলে ফেরত > 0

local PBX = "sip:172.30.0.11:5060"

local function relay()
    if KSR.tm.t_relay() < 0 then KSR.sl.sl_reply_error() end
    KSR.x.exit()
end

local function reply(code, text)
    KSR.sl.sl_send_reply(code, text)
    KSR.x.exit()
end

local function authenticate()
    local realm = KSR.kx.gete_fhost()
    if KSR.auth_db.auth_check(realm, "subscriber", 1) < 0 then
        KSR.auth.auth_challenge(realm, 1)
        KSR.x.exit()
    end
    if not KSR.is_REGISTER() then KSR.auth.consume_credentials() end
end

-- request_route-এর জায়গায়
function ksr_request_route()
    if KSR.maxfwd.process_maxfwd(10) < 0 then reply(483, "Too Many Hops") end
    if KSR.is_CANCEL() then
        if KSR.tm.t_check_trans() > 0 then relay() end
        return 1
    end
    if KSR.siputils.has_totag() > 0 then
        if KSR.rr.loose_route() > 0 then relay() end
        if KSR.is_ACK() then
            if KSR.tm.t_check_trans() > 0 then relay() end
            return 1
        end
        reply(404, "Not here")
    end

    authenticate()
    if KSR.is_REGISTER() then
        KSR.registrar.save("location", 0)
        return 1
    end
    if KSR.is_INVITE() then KSR.rr.record_route() end

    -- রাত ৮টার পরে সব call PBX-এর night menu-তে: Lua-র সাধারণ if দিয়েই
    local hour = tonumber(os.date("%H"))
    if FORCE_NIGHT or hour >= 20 and KSR.kx.gete_ruser() == "300" then
        KSR.pv.sets("$du", PBX)
        relay()
    end

    if KSR.registrar.lookup("location") < 0 then
        KSR.pv.sets("$du", PBX)              -- ফোন নেই: PBX দেখুক
    end
    KSR.tm.t_on_reply("ksr_onreply_log")
    relay()
end

function ksr_onreply_log()
    KSR.info("উত্তর " .. KSR.kx.gets_status() .. " " .. KSR.pv.gete("$fU") .. " → " .. KSR.pv.gete("$tU") .. "\n")
    return 1
end
```

### পুরনো ভাষা থেকে নতুনে

| নিজের ভাষা | KEMI Lua |
|---|---|
| `t_relay()` | `KSR.tm.t_relay()` |
| `if (!lookup("location"))` | `if KSR.registrar.lookup("location") < 0 then` |
| `is_method("INVITE")` | `KSR.is_INVITE()` |
| `$fU` | `KSR.kx.gete_fuser()` বা `KSR.pv.gete("$fU")` |
| `$du = "sip:..."` | `KSR.pv.sets("$du", "sip:...")` |
| `exit;` | `KSR.x.exit()` |
| `xlog("L_INFO", ...)` | `KSR.info(...)` |
| `t_on_failure("X")` | `KSR.tm.t_on_failure("ksr_failure_x")` |

⚠️ **সবচেয়ে সাধারণ ভুল:** Lua-তে `0` আর `-1` দুটোই **true**। তাই `if KSR.tm.t_relay() then` সবসময় সত্যি। সবসময় `> 0` বা `< 0` লিখুন।

⚠️ `modparam("usrloc", "preload", "location")` ভুললে `domain [location] not found`। নিজের ভাষার config-এ Kamailio আগে থেকেই `save("location")` লেখা দেখে table বানায়; Lua file-এর ভেতরটা সে দেখে না।

---

## 25.3 Python

```python
# Kamailio-র routing, Python-এ (app_python3s)
import KSR

PBX = "sip:172.30.0.11:5060"


def relay():
    if KSR.tm.t_relay() < 0:
        KSR.sl.sl_reply_error()
    return 1


def ksr_request_route():
    if KSR.maxfwd.process_maxfwd(10) < 0:
        KSR.sl.sl_send_reply(483, "Too Many Hops")
        return 1
    if KSR.is_CANCEL():
        return relay() if KSR.tm.t_check_trans() > 0 else 1
    if KSR.siputils.has_totag() > 0:
        if KSR.rr.loose_route() > 0:
            return relay()
        if KSR.is_ACK():
            return relay() if KSR.tm.t_check_trans() > 0 else 1
        KSR.sl.sl_send_reply(404, "Not here")
        return 1

    realm = KSR.kx.gete_fhost()
    if KSR.auth_db.auth_check(realm, "subscriber", 1) < 0:
        KSR.auth.auth_challenge(realm, 1)
        return 1
    if KSR.is_REGISTER():
        KSR.registrar.save("location", 0)
        return 1
    KSR.auth.consume_credentials()
    if KSR.is_INVITE():
        KSR.rr.record_route()
    if KSR.registrar.lookup("location") < 0:
        KSR.pv.sets("$du", PBX)
    return relay()
```

⚠️ `app_python3s`-এ `ksr_request_route()` কোনো argument নেয় না। পুরনো `app_python3`-র উদাহরণে `(self, msg)` থাকে, copy করলে চলবে না।

⚠️ Python-এ এক একটা process-এর ভেতরে আটকে থাকা কাজ (`requests.get`, `time.sleep`) মানে সেই worker থেমে গেল। HTTP-র জন্য এখানেও `http_async_client`।

---

## 25.4 চালিয়ে দেখা

```bash
./lab.sh use 25-kemi-lua && ./lab.sh test 25
./lab.sh use 25-kemi-python && ./lab.sh test 25
```

```text
✅ register (script থেকে)
✅ call ও BYE
✅ ফোন নেই → pbx1
✅ ভুল password: 401
```

### Restart ছাড়া বদল ⭐

1. `kemi.lua`-তে `PBX` বদলে `172.30.0.12` করুন
2. `./lab.sh cmd app_lua.reload`
3. পরের call pbx2-তে। চলমান call-এর কিছু হয়নি

⚠️ File-এ syntax ভুল থাকলে reload-এর পর call ভাঙবে। আগে দেখে নিন:

```bash
luac -p kemi.lua && ./lab.sh cmd app_lua.reload
python3 -m py_compile kemi.py
```

Python-এ একই: `./lab.sh cmd app_python3s.reload`।

---

## 25.5 কোন function আছে

```bash
./lab.sh cmd app_lua.api_list | head -40
```

Online তালিকা: `kamailio.org/docs/tutorials/devel/kamailio-kemi-framework/`

---

## 25.6 কোনটা নেব

| আপনার অবস্থা | নিন |
|---|---|
| শিখছেন, SBC বা load balancer | নিজের ভাষা |
| যুক্তি জটিল, রোজ বদলায় | Lua |
| দল শুধু Python জানে, call মাঝারি | Python |
| খুব জটিল ব্যবসায়িক নিয়ম | API ([Module 23](23-http-api.md)), Kamailio সরল রাখুন |

দুটো মেশানোও যায়: নিজের ভাষার config থেকে `lua_run("function_name")`।

---

## ✅ Checkpoint

- [ ] KEMI-তে কী বদলায়, কী বদলায় না জানি
- [ ] Lua-র `< 0` ভুলটা জানি
- [ ] Restart ছাড়া routing বদলেছি

## 🧪 Practice

1. Lua-তে একটা table বানান: `{["700"]="pbx1", ["800"]="pbx2"}`, নম্বর দেখে পাঠান।
2. Module 8-এর voicemail failover Lua-তে লিখুন।
3. ইচ্ছা করে syntax ভুল করে reload দিন, call দিয়ে দেখুন, ঠিক করুন।

---

[⬅ পূর্ববর্তী: নজরদারি](24-monitoring.md) | [Course home](README.md) | [পরবর্তী: High Availability ➡](26-ha.md)
