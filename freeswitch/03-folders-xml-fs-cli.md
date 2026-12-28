# Module 03: Folder, XML config ও fs_cli

[⬅ পূর্ববর্তী: Lab তৈরি ও Install](02-lab-and-install.md) | [Course home](README.md) | [পরবর্তী: প্রথম call ➡](04-first-call.md)

**Level:** Beginner · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Config folder-এর মানচিত্র](images/config-map.svg)

## 3.1 কোথায় কী থাকে

| জায়গা | কী |
|---|---|
| `/etc/freeswitch/` | ⭐ সব config |
| `/usr/share/freeswitch/sounds/` | কণ্ঠের file |
| `/usr/share/freeswitch/scripts/` | Lua script |
| `/var/log/freeswitch/freeswitch.log` | Log |
| `/var/lib/freeswitch/recordings/` | Recording |
| `/var/lib/freeswitch/storage/` | Voicemail |
| `/var/lib/freeswitch/db/` | ছোট ছোট SQLite database |

পুরনো guide-এ `/usr/local/freeswitch/conf` দেখলে: সেটা নিজে build করা server-এর পুরনো জায়গা। নিজেরটা জানতে:

```bash
fs_cli -x 'global_getvar conf_dir'
```

`/etc/freeswitch`-এর ভেতর:

| File বা folder | কাজ |
|---|---|
| `freeswitch.xml` | মূল file, বাকি সবাইকে ডাকে |
| `vars.xml` | ⭐ সবার জন্য common মান: password, domain, codec |
| `sip_profiles/` | SIP দরজা: `internal.xml`, `external.xml` |
| `sip_profiles/external/` | Provider (gateway), প্রতিটা এক file |
| `directory/default/` | User, প্রতিটা এক file |
| `dialplan/default/` | ভেতরের call-এর নিয়ম |
| `dialplan/public/` | বাইরের call-এর নিয়ম |
| `ivr_menus/` | IVR menu |
| `autoload_configs/` | প্রতিটা module-এর নিজের config |

## 3.2 XML: ৫ মিনিটে যতটুকু লাগে

```xml
<extension name="hello">
  <condition field="destination_number" expression="^7000$">
    <action application="answer"/>
  </condition>
</extension>
```

- `<extension>` খুললে `</extension>` দিয়ে বন্ধ করতে হয়
- ভেতরে কিছু না থাকলে এক লাইনেই বন্ধ: `<action ... />`
- `name="hello"` এগুলো **attribute**, মান সবসময় `"` এর ভেতর
- `<!-- এটা মন্তব্য -->` FreeSWITCH পড়ে না

বিশেষ চিহ্ন সরাসরি লেখা যায় না:

| চাই | লিখুন |
|---|---|
| `&` | `&amp;` |
| `<` | `&lt;` |
| `"` (মানের ভেতরে) | `&quot;` |

## 3.3 X-PRE-PROCESS: XML পড়ার আগের ধাপ

```xml
<X-PRE-PROCESS cmd="set" data="domain=192.168.1.10"/>
<X-PRE-PROCESS cmd="include" data="default/*.xml"/>
```

প্রথমটা একটা মান বানায়, পরে `$${domain}` লিখলে সেটা বসে। দ্বিতীয়টা অন্য file এনে এখানে জুড়ে দেয়।

⭐ **দুই রকম `$`, সবচেয়ে বেশি গুলিয়ে যাওয়া জিনিস:**

| লেখা | কখন বসে | উদাহরণ |
|---|---|---|
| `$${domain}` | **একবার**, config load হওয়ার সময় | সব call-এ এক |
| `${caller_id_number}` | **প্রতিটা call-এ** নতুন করে | কে call করছে |

⚠️ **তিনটা ফাঁদ, তিনটাই এই course বানাতে গিয়ে সত্যি পড়েছি:**

1. `X-PRE-PROCESS` মন্তব্যে (`<!-- -->`) ঢাকা যায় না, তবু চলে। বন্ধ করতে line মুছুন, বা `X-` বদলে `Z-` করুন।
2. **এক line-এ একটাই** `X-PRE-PROCESS`। এক line-এ পরপর দুটো লিখলে file ভেঙে যায়।
3. Include করা file-এ `<include>` আর `</include>` **নিজের নিজের আলাদা line-এ** থাকতে হবে। `<include><extension ...>` এক line-এ লিখলে `unexpected closing tag` আসে।

## 3.4 বদলানোর পরে কী চালাবেন

| কী বদলেছেন | Command |
|---|---|
| Dialplan, directory, IVR menu | `reloadxml` |
| নতুন gateway (`sip_profiles/external/x.xml`) | `sofia profile external rescan` |
| Profile-এর port, IP, TLS | `sofia profile internal restart` (⚠️ ওই profile-এর call কাটে) |
| ACL | `reloadacl` |
| Module-এর config | `reload mod_callcenter` |
| `vars.xml` | `reloadxml`, আর যেখানে মানটা লাগে সেটার restart |
| `switch.conf.xml` | পুরো FreeSWITCH restart |

🔴 **`reloadxml` মিথ্যা `+OK` দেয়।** XML ভুল হলে এমন দেখায়:

```
+OK [[error near line 6486]: unexpected closing tag </context>]
```

`+OK` দেখে খুশি হবেন না, পুরো line পড়ুন। ভালো হলে `+OK [Success]`। ভুল হলে FreeSWITCH **আগের config দিয়েই** চলে, তাই call চলে কিন্তু আপনার বদল আসে না।

Line নম্বরটা কোন file-এর? সব file জুড়ে বানানো এই file-এর:

```bash
sed -n '6475,6490p' /var/log/freeswitch/freeswitch.xml.fsxml
```

আর reload-এর **আগেই** একটা file পরীক্ষা:

```bash
apt install -y libxml2-utils
xmllint --noout /etc/freeswitch/dialplan/default/00_lab.xml && echo ঠিক আছে
```

## 3.5 fs_cli: আপনার control room

```bash
fs_cli
```

ভেতরে ঢুকে (শুরুতে `/` দিলে সেটা fs_cli-র নিজের command):

| Command | কাজ |
|---|---|
| `status` | বেঁচে আছে? কত call? |
| `sofia status` | SIP দরজা ও gateway |
| `sofia status profile internal reg` | ⭐ কোন কোন ফোন login করা |
| `show channels` | এখন চলা প্রতিটা leg |
| `show calls` | জোড়া লাগা call |
| `/log 7` | সব log দেখাও, `/log 0` বন্ধ |
| `sofia global siptrace on` | SIP message দেখাও, `off` বন্ধ |
| `reloadxml` | Config আবার পড়ো |
| `uuid_kill <uuid>` | একটা call কাটো |
| `hupall` | ⚠️ সব call কাটো |
| `/exit` | বের হও (FreeSWITCH চলতেই থাকে) |

Tab চাপলে নাম পূরণ হয়। বাইরে থেকে এক command: `fs_cli -x 'show channels'`।

🔴 `shutdown` বা `fsctl shutdown` লিখলে পুরো server থামে। বের হতে `/exit`।

## 3.6 Module

FreeSWITCH-এর প্রতিটা ক্ষমতা আলাদা **module**: `mod_sofia` SIP, `mod_conference` meeting, `mod_lua` script।

```bash
fs_cli -x 'module_exists mod_callcenter'
fs_cli -x 'load mod_callcenter'
```

`load` শুধু এখনকার জন্য। সবসময় চাইলে `autoload_configs/modules.conf.xml`-এ মন্তব্য তুলে দিন।

⭐ যা লাগে না তা load করবেন না। কম module মানে কম আক্রমণের পথ।

## Practice

1. `7000`-এর extension-এ ইচ্ছা করে একটা `</condition>` মুছুন, `reloadxml` চালান, line নম্বর ধরে ভুল খুঁজুন, ঠিক করুন।
2. `fs_cli`-তে `/log 7` দিয়ে রাখুন, পরের module-এ call করার সময় চোখ রাখুন।

**Checkpoint:** `$${x}` আর `${x}`-এর তফাত, আর `reloadxml`-এর সত্যিকারের "ঠিক আছে" কেমন দেখায়, বলতে পারলে এগোন।

---

[⬅ পূর্ববর্তী: Lab তৈরি ও Install](02-lab-and-install.md) | [Course home](README.md) | [পরবর্তী: প্রথম call ➡](04-first-call.md)
