# Module 08: Directory: user, group, domain

[⬅ পূর্ববর্তী: Dialplan গভীরে](07-dialplan-advanced.md) | [Course home](README.md) | [পরবর্তী: Gateway ➡](09-gateways-trunks.md)

**Level:** Intermediate · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Directory-র গঠন](images/directory.svg)

## 8.1 Directory কোথায় কোথায় লাগে

Directory শুধু password-এর খাতা নয়:

1. ফোন **login** করলে password মেলায়
2. Call এলে `user_context` দেখে dialplan-এর ঘর ঠিক করে
3. `user/1001` ডায়াল করলে তার **ফোনটা কোথায়** খুঁজে দেয়
4. Voicemail-এর PIN, email
5. `verto`, conference moderator

## 8.2 পুরো একটা user

`/etc/freeswitch/directory/default/rahima.xml` (নিজের উদাহরণ):

```xml
<include>
  <user id="1025">
    <params>
      <param name="password" value="এখানে-লম্বা-random"/>
      <param name="vm-password" value="83017"/>
      <param name="vm-mailto" value="rahima@example.com"/>
      <param name="vm-attach-file" value="true"/>
    </params>
    <variables>
      <variable name="user_context" value="default"/>
      <variable name="toll_allow" value="local,domestic"/>
      <variable name="accountcode" value="sales"/>
      <variable name="effective_caller_id_name" value="Rahima Sales"/>
      <variable name="effective_caller_id_number" value="1025"/>
      <variable name="outbound_caller_id_number" value="09610000001"/>
      <variable name="callgroup" value="sales"/>
    </variables>
  </user>
</include>
```

`params` হলো FreeSWITCH-এর জন্য setting। ⭐ `variables` হলো **এই user-এর প্রতিটা call-এ** লেগে যাওয়া variable, dialplan-এ `${toll_allow}` নামে পাওয়া যায়।

1025 যেন ডায়াল করা যায়: vanilla-র `Local_Extension`-এর regex `^(10[01][0-9])$` বদলে `^(10[0-9][0-9])$` করুন।

## 8.3 Password: ভুলের সবচেয়ে দামি জায়গা

🔴 Vanilla-র ২০টা user-ই এক password ব্যবহার করে (`default_password`)। শেখার জন্য ঠিক, অফিসে নয়: একজনের password বের হলে সবার বের হয়।

```bash
openssl rand -base64 18
```

প্রত্যেকের আলাদা। চাইলে file-এ আসল password না রেখে তার **hash**:

```bash
echo -n '1025:192.168.1.10:আসল-password' | md5sum
```

```xml
<param name="a1-hash" value="এখানে-md5-এর-৩২-অক্ষর"/>
```

Format: `user:domain:password`। Domain বদলালে hash-ও বদলাতে হবে। (হ্যাঁ, এই hash চুরি হলেও login করা যায়। সুবিধা একটাই: মানুষটা অন্য জায়গায় যে password ব্যবহার করে সেটা ফাঁস হয় না।)

Login বাদেই user আর তার মান দেখা:

```bash
fs_cli -x 'user_exists id 1025 192.168.1.10'
fs_cli -x 'user_data 1025@192.168.1.10 var toll_allow'
fs_cli -x 'xml_locate directory domain name 192.168.1.10'
```

## 8.4 Group: এক নম্বরে পুরো দল

`directory/default.xml`-এ:

```xml
<group name="sales">
  <users>
    <user id="1000" type="pointer"/>
    <user id="1001" type="pointer"/>
  </users>
</group>
```

`type="pointer"` মানে "আসল user অন্যখানে, এখানে শুধু নাম"। Dialplan-এ:

```xml
<action application="bridge" data="${group_call(sales@${domain_name}+E)}"/>
```

| শেষে | মানে |
|---|---|
| `+A` | সবাই একসাথে |
| `+F` | একজনের পর একজন |
| ⭐ `+E` | সবাই একসাথে, আর প্রত্যেকের সব ফোন (`:_:`) |

Vanilla-তে `2000` = sales, `2001` = support, `2002` = billing।

## 8.5 dial-string: `user/1001` আসলে কী

`directory/default.xml`-এ সবার জন্য একটা লম্বা line আছে, মূল অংশ:

```
${sofia_contact(*/${dialed_user}@${dialed_domain})},${verto_contact(...)}
```

মানে "এই user এখন কোথায় login করা, খুঁজে আনো"। নিজে দেখুন:

```bash
fs_cli -x 'sofia_contact */1001@192.168.1.10'
```

```
sofia/internal/sip:1001@192.168.1.20:5060;fs_nat=yes
```

`error/user_not_registered` এলে সে login করা নেই।

**এক user, দুই ফোন:** `internal.xml`-এ `<param name="multiple-registrations" value="contact"/>` দিয়ে profile restart করুন। তারপর desk phone আর মোবাইল একসাথে বাজবে ([Module 07](07-dialplan-advanced.md)-এর `:_:` মনে রেখে)।

**ফোন বন্ধ থাকলে মোবাইলে:** একজন user-এর নিজের `dial-string` লিখে দিন:

```xml
<param name="dial-string" value="{presence_id=${dialed_user}@${dialed_domain}}${sofia_contact(*/${dialed_user}@${dialed_domain})}|sofia/gateway/provider1/8801711223344"/>
```

## 8.6 Domain: এক server, অনেক কোম্পানি

FreeSWITCH-এর বড় শক্তি: `1001@alpha.example.com` আর `1001@beta.example.com` **দুজন আলাদা মানুষ**।

`/etc/freeswitch/directory/alpha.xml`:

```xml
<include>
  <domain name="alpha.example.com">
    <params>
      <param name="dial-string" value="{sip_invite_domain=${dialed_domain},presence_id=${dialed_user}@${dialed_domain}}${sofia_contact(*/${dialed_user}@${dialed_domain})}"/>
    </params>
    <variables>
      <variable name="user_context" value="alpha"/>
    </variables>
    <groups><group name="default"><users>
      <user id="1001"><params><param name="password" value="লম্বা-random"/></params></user>
    </users></group></groups>
  </domain>
</include>
```

আর `internal.xml`-এ `force-register-domain`, `force-subscription-domain`, `force-register-db-domain` তিনটা line মুছতে হয়, না হলে সবাই এক domain-এ চলে যায়। প্রতি কোম্পানির নিজের context (`dialplan/alpha.xml`)। পুরোটা: [Module 30](30-fusionpbx-multitenant-modules.md)।

## Practice

1. নিজের নামে user বানান, আলাদা password, `toll_allow` শুধু `local`। মোবাইল নম্বরে call করে দেখুন আটকায় কি না ([Module 09](09-gateways-trunks.md)-এর পরে)।
2. `sales` group-এ নিজের দুই ফোন ঢুকিয়ে `2000` ডায়াল করুন।

**Checkpoint:** `params` আর `variables`-এর তফাত, আর `sofia_contact` কী ফেরত দেয়।

---

[⬅ পূর্ববর্তী: Dialplan গভীরে](07-dialplan-advanced.md) | [Course home](README.md) | [পরবর্তী: Gateway ➡](09-gateways-trunks.md)
