# Module 17: Lua দিয়ে call চালানো

[⬅ পূর্ববর্তী: NAT](16-nat-codec-media.md) | [Course home](README.md) | [পরবর্তী: Event Socket ➡](18-event-socket-inbound.md)

**Level:** Advanced · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Lua কোথায় বসে](images/lua.svg)

## 17.1 কেন Lua

XML dialplan "নম্বর মিললে এটা করো" ভালো পারে। কিন্তু "PIN মেলাও, ৩ বার সুযোগ দাও, database দেখো, তারপর..." XML-এ কষ্টের। **Lua** ছোট, দ্রুত, FreeSWITCH-এর ভেতরেই চলে (`mod_lua` সবসময় load থাকে)।

| কাজ | কী দিয়ে |
|---|---|
| সাধারণ routing | XML |
| ছোট IVR, PIN, DB দেখা | ⭐ Lua |
| বড় logic, web, AI, অনেক call একসাথে | Event Socket ([Module 18](18-event-socket-inbound.md), 19) |

## 17.2 প্রথম script

`/usr/share/freeswitch/scripts/hello.lua`:

```lua
session:answer()
session:sleep(300)
local num = session:getVariable("caller_id_number")
freeswitch.consoleLog("notice", "hello.lua: caller " .. num .. "\n")
session:streamFile("ivr/ivr-hello.wav")
session:hangup()
```

```xml
<action application="lua" data="hello.lua"/>
```

⭐ `.lua` file বদলালে `reloadxml` লাগে **না**, পরের call-ই নতুনটা চালায়।

⭐ `consoleLog`-এর শেষে `\n` দিন, না হলে log-এর line জোড়া লেগে যায়।

## 17.3 আসল উদাহরণ: PIN দিয়ে call

`labs/scripts/pin.lua` (`7400`), মূল অংশ:

```lua
local PINS = { ["2468"] = "Sales", ["1357"] = "Office" }

if not session:ready() then return end
session:answer()
session:sleep(300)

local list = {}
for p in pairs(PINS) do list[#list + 1] = p end

local pin = session:playAndGetDigits(4, 4, 3, 5000, "#",
  "ivr/ivr-please_enter_pin_followed_by_pound.wav",
  "ivr/ivr-pin_or_extension_is-invalid.wav",
  "^(" .. table.concat(list, "|") .. ")$")

if not PINS[pin] then
  session:streamFile("ivr/ivr-access_denied.wav")
  session:hangup("CALL_REJECTED")
  return
end
session:setVariable("accountcode", PINS[pin])
```

`playAndGetDigits`-এর ক্রম:

| ক্রম | এখানে | মানে |
|---|---|---|
| ১, ২ | `4, 4` | কম ও বেশি কত অঙ্ক |
| ৩ | `3` | কয়বার সুযোগ |
| ৪ | `5000` | কত ms অপেক্ষা |
| ৫ | `"#"` | শেষের বোতাম |
| ৬, ৭ | file | প্রশ্ন, ভুলের বার্তা |
| ৮ | regex | কোনটা ঠিক |

💡 প্রথম সংস্করণে regex ছিল `\\d{4}`। তাতে যেকোনো ৪ অঙ্কই "ঠিক", তাই ভুল PIN-এ দ্বিতীয় সুযোগ ছাড়াই call কাটত। PIN-এর তালিকা থেকেই regex বানানোতে ৩ বার সুযোগ FreeSWITCH নিজে দেয়।

## 17.4 session-এর দরকারি method

| Method | কাজ |
|---|---|
| ⭐ `session:ready()` | Caller এখনো আছে? প্রতিটা loop-এ দেখুন |
| `session:answer()`, `hangup("CAUSE")` | |
| `session:streamFile(f)` | বাজাও |
| `session:playAndGetDigits(...)` | বাজিয়ে অঙ্ক নাও |
| `session:getVariable(k)`, `setVariable(k, v)` | |
| `session:execute(app, data)` | যেকোনো dialplan application |
| `session:recordFile(f, max, thr, sil)` | Record |
| `session:setAutoHangup(false)` | Script শেষে call কাটো না, dialplan চলুক |
| `session:setHangupHook("fn")` | Caller রাখলে এই function |

🔴 সবচেয়ে সাধারণ ভুল:

```lua
while true do
  session:streamFile("x.wav")
end
```

Caller রেখে দিলেও চলতে থাকে, CPU ১০০%। লিখুন `while session:ready() do`।

## 17.5 Database

```lua
local dbh = freeswitch.Dbh("sqlite:///var/lib/freeswitch/db/shop.db")
assert(dbh:connected())

local id = session:getVariable("order_id") or ""
if not id:match("^%d+$") then return end

local status
dbh:query("SELECT status FROM orders WHERE id='" .. id .. "'", function(row)
  status = row.status
end)
dbh:release()
```

PostgreSQL হলে শুধু প্রথম line: `freeswitch.Dbh("pgsql://hostaddr=10.0.0.5 dbname=shop user=fs password=...")` (`mod_pgsql` load থাকতে হবে)।

🔴 **SQL injection ফোনেও হয়।** Caller ID, SIP header, সব বাইরের লোকের লেখা। Query-তে বসানোর আগে `id:match("^%d+$")` দিয়ে শুধু অঙ্ক নিশ্চিত করুন। `Dbh`-এ placeholder নেই, তাই এই যাচাই বাদ দেওয়ার সুযোগ নেই।

`dbh:release()` ভুললে connection জমতে থাকে, একসময় সব script আটকে যায়।

## 17.6 API, HTTP, পেছনে চলা script

```lua
local api = freeswitch.API()
local n = api:executeString("show channels count")
```

**HTTP** (CRM থেকে নাম আনা): `mod_curl` load করে

```lua
session:execute("curl", "https://crm.example.com/api/caller?num=" .. num .. " json")
local out = session:getVariable("curl_response_data")
```

⚠️ API ধীর হলে caller নীরবতা শোনে। আগে music বা "একটু অপেক্ষা করুন" বাজান, আর API-তে ২-৩ সেকেন্ডের বেশি সময় দেবেন না।

Call ছাড়া script চালানো:

```bash
fs_cli -x 'lua report.lua'
fs_cli -x 'luarun nightly.lua'
```

`lua` শেষ হওয়া পর্যন্ত অপেক্ষা করে আর `stream:write()`-এর লেখা দেখায়; `luarun` পেছনে চালায়। FreeSWITCH চালু হলেই চালাতে `lua.conf.xml`-এ `<param name="startup-script" value="nightly.lua"/>`।

`session` শুধু call থেকে ডাকলে থাকে, fs_cli থেকে নয়।

## Practice

1. `7400`-এ ভুল PIN ৩ বার দিন, log-এ `ভুল PIN` খুঁজুন।
2. Order-এর SQLite table বানিয়ে `7450`: নম্বর নিয়ে status অনুযায়ী আলাদা file বাজাবে।
3. `setHangupHook` দিয়ে call শেষে কতক্ষণ script চলেছে log-এ লিখুন।

**Checkpoint:** `session:ready()` ছাড়া loop কেন বিপদ, আর caller ID query-তে সরাসরি বসালে কী হতে পারে।

---

[⬅ পূর্ববর্তী: NAT](16-nat-codec-media.md) | [Course home](README.md) | [পরবর্তী: Event Socket ➡](18-event-socket-inbound.md)
