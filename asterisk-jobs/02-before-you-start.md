# Module 02: কাজ নেওয়ার আগে: প্রশ্ন, access, backup, আর যে কাজ নেবেন না

[⬅ পূর্ববর্তী: বাজারের ছবি](01-voice-freelance-market.md) | [Course home](README.md) | [পরবর্তী: যে server-এ শিখবেন ও কাজ করবেন ➡](03-servers-and-lab.md)

**Level:** Beginner · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![একটা job-এর পথ](images/job-flow.svg)

## 2.1 প্রতিটা job-এর ৬ ধাপ ⭐

| ধাপ | কী করবেন | কেন |
|---|---|---|
| ১. বোঝা | নিচের প্রশ্নগুলো করুন | ভুল জিনিস বানালে সময় শেষ |
| ২. দেখা | শুধু পড়বেন, কিছু বদলাবেন না | আসল সমস্যা client-এর কথার চেয়ে আলাদা হতে পারে |
| ৩. Backup | বদলানোর আগে copy | ভুল হলে ১ মিনিটে ফেরা |
| ৪. বদলানো | একবারে একটা জিনিস | কোনটায় ঠিক হলো জানা যায় |
| ৫. প্রমাণ | আগে ও পরের log, call | Client বিশ্বাস করে |
| ৬. Delivery | ছোট report ([Module 18](18-delivery-and-practice.md)) | ভালো review |

---

## 2.2 যে প্রশ্নগুলো সবসময় করবেন

Copy করে client-কে পাঠান:

```
Hi! To start quickly, please tell me:
1. Which system? (Asterisk / FreePBX / VICIdial / other) and version, if you know it.
2. Where is the server? (AWS, office, VPS) Is it live with real calls now?
3. What exactly happens, and since when? What changed just before that?
4. One example: caller number, called number, date, time and time zone.
5. Who is the SIP provider? Can I see the trunk settings page?
6. When may I restart the phone service?
7. Do you have a backup or a snapshot from today?
```

| প্রশ্ন | কেন এত জরুরি |
|---|---|
| ৩: "কী বদলেছিল?" | অর্ধেক সমস্যার উত্তর এখানেই |
| ৪: একটা উদাহরণ call | লক্ষ line log-এর মধ্যে ঠিক জায়গাটা পাওয়া যায় |
| ৬: কখন restart করা যাবে | দিনের বেলা restart মানে চলমান সব call কাটা |

---

## 2.3 নিরাপদে access নেওয়া

**Client-এর password চাইবেন না। নিজের public key দিন।**

```bash
ssh-keygen -t ed25519 -f ~/.ssh/client-abc -C "rahim-freelance"
cat ~/.ssh/client-abc.pub
```

| অংশ | মানে |
|---|---|
| `-t ed25519` | Key-র ধরন, এখনকার ভালো পছন্দ |
| `-f ~/.ssh/client-abc` | File-এর নাম। প্রতি client-এর আলাদা key |
| `-C "..."` | নাম লেখা, যাতে client চিনতে পারে কার key |
| `.pub` | শুধু এটাই পাঠাবেন। `.pub` ছাড়া file-টা গোপন |

Client-কে বলুন:

```bash
sudo adduser rahim
sudo usermod -aG sudo rahim
sudo mkdir -p /home/rahim/.ssh
echo 'ssh-ed25519 AAAA... rahim-freelance' | sudo tee /home/rahim/.ssh/authorized_keys
sudo chown -R rahim:rahim /home/rahim/.ssh
sudo chmod 700 /home/rahim/.ssh
sudo chmod 600 /home/rahim/.ssh/authorized_keys
```

কাজ শেষে client `sudo deluser rahim` চালালেই আপনার access শেষ। এটা নিজে থেকে মনে করিয়ে দিন, বিশ্বাস বাড়ে।

---

## 2.4 দেখা: প্রথম ৫ মিনিট

```bash
uptime; df -h; free -m
sudo asterisk -rx 'core show version'
sudo asterisk -rx 'core show uptime'
sudo asterisk -rx 'core show channels count'
sudo asterisk -rx 'pjsip show registrations'
sudo asterisk -rx 'pjsip show contacts'
sudo tail -100 /var/log/asterisk/full
```

| Command | কী খুঁজছি |
|---|---|
| `df -h` | কোনো disk `100%`? তাহলে log আর recording-এ ভরে গেছে |
| `free -m` | `available` প্রায় ০? RAM শেষ |
| `core show uptime` | কয়েক মিনিট আগে নিজে restart হয়েছে? মানে crash করছে |
| `core show channels count` | এখন কয়টা call চলছে। ০ না হলে restart নয় |
| `pjsip show registrations` | Trunk `Registered`? |
| `pjsip show contacts` | ফোনগুলো `Avail`? |

---

## 2.5 Backup: এক command

```bash
sudo tar czf /root/before-$(date +%F-%H%M).tar.gz /etc/asterisk /var/lib/asterisk/astdb.sqlite3
sudo mysqldump --single-transaction --databases asterisk > /root/db-$(date +%F).sql
```

| অংশ | মানে |
|---|---|
| `tar czf` | `c` = বানাও, `z` = ছোট করো, `f` = এই নামে |
| `$(date +%F-%H%M)` | নামের ভেতরে তারিখ ও সময় বসে |
| `--single-transaction` | চলমান database না আটকে copy নাও (InnoDB) |

💡 Cloud server হলে সাথে একটা **snapshot**-ও নিতে বলুন। FreePBX হলে আগে GUI-র **Backup & Restore**।

ফেরত যাওয়া:

```bash
sudo tar xzf /root/before-2026-12-28-1430.tar.gz -C /
sudo asterisk -rx 'core reload'
```

---

## 2.6 🚫 যে কাজ নেবেন না

Research-এর সময় এই ধরনের post-ও পাওয়া গেছে। এগুলো ১০০-র তালিকায় রাখা হয়নি।

| Post-এ যা লেখা | আসলে কী | ঝুঁকি |
|---|---|---|
| "Caller ID spoofing", "অন্যের নম্বর দেখাতে হবে" | প্রতারণা | অনেক দেশে অপরাধ |
| "IPRN", "high traffic to premium numbers" | Toll fraud হতে পারে | Account ban, মামলা |
| "PCH sweepstakes leads"-এর dialer | লটারির নামে প্রতারণার পুরনো ধরন | প্রতারণায় সাহায্য |
| "Bank/OTP verification IVR" | OTP চুরির bot | সরাসরি অপরাধ |
| "SIM box, termination business" | অবৈধ VoIP | ⚠️ বাংলাদেশে BTRC-র অভিযান, জরিমানা ([Module 12](12-gsm-gateway.md)) |
| "Bypass spam filter, rotate caller ID" | Spam call | Provider বন্ধ করে দেবে |
| "Upwork-এর বাইরে টাকা দেব" | নিয়ম ভাঙা | Account বন্ধ |

**ভদ্রভাবে না বলা:**

```
Thank you for the invite. I only work on calling systems where people agreed
to be called and the caller ID belongs to the business, so I can't take this one.
Good luck with your project.
```

### Outbound call-এর আইন, এক টেবিলে

যেকোনো dialer কাজের আগে জিজ্ঞেস করুন: **"এই মানুষগুলো call পেতে রাজি হয়েছে, তার প্রমাণ আছে?"**

| বিষয় | USA (ডিসেম্বর ২০২৬) |
|---|---|
| AI বা আগে record করা কণ্ঠ | আগে অনুমতি লাগে। বিক্রির call হলে **লিখিত** অনুমতি |
| সময় | যাকে call করছেন তার এলাকার সকাল ৮টা থেকে রাত ৯টা |
| Do Not Call তালিকা | Campaign-এর আগে মিলিয়ে বাদ দিতে হয় |
| "আর call করবেন না" | সর্বোচ্চ ১০ কর্মদিবসের মধ্যে মানতে হয় |
| ভুলের দাম | প্রতি call-এ $৫০০ থেকে $১,৫০০ |

অন্য দেশে নিয়ম আলাদা। আপনি উকিল নন, তাই লিখে দিন: *"Legal compliance of the contact list is the client's responsibility."* তবু পরিষ্কার অবৈধ মনে হলে কাজ নেবেন না। ([সূত্র](https://biglysales.com/ftc-fcc-ai-calling-rules/))

---

## ✅ Checkpoint

- [ ] ৭টা প্রশ্ন আমার কাছে copy করা আছে
- [ ] প্রতি client-এর আলাদা SSH key বানাতে পারি
- [ ] Backup নিতে ও ফেরত যেতে পারি, দুটোই নিজে করে দেখেছি
- [ ] কোন কাজ নেব না, জানি

## 🧪 Practice

নিজের lab server-এ 2.5-এর backup নিন। `/etc/asterisk/extensions.conf` মুছে ফেলুন। তারপর backup থেকে ফিরিয়ে আনুন। কত মিনিট লাগল লিখে রাখুন।

---

[⬅ পূর্ববর্তী: বাজারের ছবি](01-voice-freelance-market.md) | [Course home](README.md) | [পরবর্তী: যে server-এ শিখবেন ও কাজ করবেন ➡](03-servers-and-lab.md)
