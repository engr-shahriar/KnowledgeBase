# Module 20: Database: user ও config বাইরে রাখা

[⬅ পূর্ববর্তী: Event Socket](19-event-socket-outbound-dialer.md) | [Course home](README.md) | [পরবর্তী: TLS ও SRTP ➡](21-tls-srtp.md)

**Level:** Advanced · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![mod_xml_curl কীভাবে কাজ করে](images/xml-curl.svg)

## 20.1 দুই রকম database ব্যবহার

| | কী রাখে | কেন |
|---|---|---|
| ক. **নিজের তথ্য** | User, নম্বর, নিয়ম | ৫০০ user-এর জন্য ৫০০ XML file সামলানো অসম্ভব |
| খ. **FreeSWITCH-এর ভেতরের তথ্য** | Registration, চলমান call | দুই server একসাথে চলতে ([Module 28](28-high-availability.md)) |

ক-এর জন্য `mod_xml_curl`। খ-এর জন্য `core-db-dsn`।

## 20.2 mod_xml_curl

FreeSWITCH যখনই কোনো user খোঁজে, আপনার web server-কে জিজ্ঞেস করে। আপনি XML ফেরত দেন।

```
ফোন: "আমি 2001"  →  FreeSWITCH  →  POST http://127.0.0.1:8090/
                                     section=directory, user=2001, domain=192.168.1.10
                                ←  <document>...</document>
```

`autoload_configs/xml_curl.conf.xml`:

```xml
<binding name="users">
  <param name="gateway-url" value="http://127.0.0.1:8090/" bindings="directory"/>
  <param name="timeout" value="3"/>
</binding>
```

`bindings` হতে পারে `directory`, `dialplan`, `configuration`, `phrases`, `|` দিয়ে একাধিক।

## 20.3 চালানো

```bash
cd labs/esl
python3 xmlcurl_server.py init 192.168.1.10
python3 xmlcurl_server.py &
fs_cli -x 'load mod_xml_curl'
```

`init` দুই user (2001, 2002) বানিয়ে তাদের password ছাপে। 2001 নামে ফোনে login করুন। কোনো XML file নেই, তবু হয়।

`xmlcurl_server.py` যা শেখায়:

1. **Not found মানে XML-ই, 404 নয়:**

```xml
<document type="freeswitch/xml"><section name="result">
  <result status="not found"/>
</section></document>
```

এটা পেলে FreeSWITCH নিজের file-এ খোঁজে, তাই 1001 আগের মতোই চলে।

2. **SQL-এ placeholder** (`?`), কারণ user নাম আসে বাইরের ফোন থেকে
3. **`quoteattr`** দিয়ে প্রতিটা মান escape, না হলে নামের ভেতরের `"` দিয়ে XML ভাঙা বা বাড়তি variable ঢোকানো যায়
4. Password নয়, **`a1-hash`** রাখা ([Module 08](08-directory-users.md))
5. `dial-string` domain-এর params-এ, না হলে login হবে কিন্তু `user/2001`-এ call যাবে না

## 20.4 দেখা আর ভুল ধরা

```bash
fs_cli -x 'xml_curl debug_on'
fs_cli -x 'xml_locate directory domain name 192.168.1.10'
```

`debug_on` প্রতিটা উত্তর `/tmp`-এ file করে রাখে। শেষে `debug_off`।

⚠️ **প্রতিটা register-এ একটা query।** ৫০০ ফোন ৬০ সেকেন্ডে register করলে সেকেন্ডে ৮টা। Server ধীর বা বন্ধ হলে ফোন login হারায়। তাই:

- `timeout` ৩ সেকেন্ডের বেশি নয়
- FreeSWITCH-এর cache: directory XML-এ `<user id="2001" cacheable="60000">` (ms), ততক্ষণ আর জিজ্ঞেস করে না। Password বদলালে `fs_cli -x 'xml_flush_cache id 2001 192.168.1.10'`
- দুটো web server, `gateway-url`-এ দ্বিতীয় binding

🔴 Web server FreeSWITCH-এর একই machine-এ না হলে HTTPS আর `gateway-credentials`। এই পথে সবার password-hash যায়।

## 20.5 Dialplan-ও database থেকে

`bindings="dialplan"` দিলে প্রতি call-এ আসে: `Caller-Destination-Number`, `Caller-Context`, `variable_sip_auth_username` ইত্যাদি। উত্তর:

```xml
<document type="freeswitch/xml">
  <section name="dialplan">
    <context name="default">
      <extension name="from_db">
        <condition field="destination_number" expression="^(\d+)$">
          <action application="bridge" data="sofia/gateway/provider1/$1"/>
        </condition>
      </extension>
    </context>
  </section>
</document>
```

⭐ সহজ মধ্যপথ: XML dialplan একটাই রাখুন, আর ভেতরে Lua দিয়ে database থেকে শুধু **গন্তব্য** আনুন। Debug অনেক সহজ।

Dialplan binding এই course-এ চালানো হয়নি, directory binding চালানো হয়েছে।

## 20.6 FreeSWITCH-এর নিজের database: SQLite থেকে PostgreSQL

Default-এ `/var/lib/freeswitch/db/*.db` (SQLite)। একটা server-এ এটাই যথেষ্ট। PostgreSQL নিন যখন:

- দুই server একই registration দেখবে (HA)
- বাইরে থেকে live channel-এর তালিকা পড়তে চান
- Disk-এ SQLite-এর লেখালেখি সমস্যা করছে

```bash
apt install -y postgresql
sudo -u postgres createuser -P freeswitch
sudo -u postgres createdb -O freeswitch freeswitch
```

`switch.conf.xml`:

```xml
<param name="core-db-dsn" value="pgsql://hostaddr=127.0.0.1 dbname=freeswitch user=freeswitch password=লম্বা-random options='-c client_min_messages=NOTICE'"/>
```

`sip_profiles/internal.xml`:

```xml
<param name="odbc-dsn" value="pgsql://hostaddr=127.0.0.1 dbname=freeswitch user=freeswitch password=লম্বা-random"/>
```

⚠️ `mod_pgsql` থাকতে হবে **`pre_load_modules.conf.xml`**-এ, `modules.conf.xml`-এ নয়: core database দরকার হয় বাকি module-এর আগে।

Table নিজে তৈরি হয়। দেখুন:

```sql
SELECT sip_user, network_ip, to_timestamp(expires) FROM sip_registrations;
SELECT cid_num, dest, read_codec, callstate FROM channels;
```

⚡ PostgreSQL ছাড়া SQLite দ্রুত করতে, `/var/lib/freeswitch/db` RAM-এ (tmpfs) রাখা যায়। Restart-এ registration হারায়, ফোন এক মিনিটে ফিরে আসে। কিন্তু voicemail আর `mod_db`-র তথ্য ওখানেই, তাই সেগুলো আগে সরান।

## Practice

1. `users.db`-তে 2003 যোগ করুন (`a1` নিজে হিসাব করে), FreeSWITCH-এ কিছু না ছুঁয়ে login করুন।
2. `active=0` করে দিন। কতক্ষণে ফোন বের হয়? (পরের register-এ)
3. Web server বন্ধ রেখে 1001 আর 2001-এর login পরীক্ষা করুন।

**Checkpoint:** "not found" উত্তর আর HTTP 500-এর তফাত FreeSWITCH-এর কাছে কী?

---

[⬅ পূর্ববর্তী: Event Socket](19-event-socket-outbound-dialer.md) | [Course home](README.md) | [পরবর্তী: TLS ও SRTP ➡](21-tls-srtp.md)
