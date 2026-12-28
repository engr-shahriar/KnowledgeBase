# Module 19: Recording: তোলা, বদলানো, রাখা

[⬅ পূর্ববর্তী: Script](18-scripts-forms-fields.md) | [Course home](README.md) | [পরবর্তী: Real-time ➡](20-realtime-and-monitoring.md)

**Level:** Intermediate · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Recording-এর কারখানা](images/recording.svg)

## 19.1 চারটা মান

Campaign → **Campaign Recording**:

| মান | Agent পারবেন? |
|---|---|
| `NEVER` | রেকর্ডই নয় |
| `ONDEMAND` | নিজে চালু ও বন্ধ |
| `ALLCALLS` | নিজে চালু হয়, বন্ধও করতে পারেন |
| `ALLFORCE` | ⭐ সব, বন্ধ করা যায় না |

User-এর override আর in-group-এর override-ও আছে। তাই "রেকর্ড হচ্ছে না" হলে তিন জায়গা দেখুন: user, in-group, campaign।

**File-এর নাম** (Campaign Rec Filename): `FULLDATE_CUSTPHONE_AGENT` → `20261228-143012_8801712345678_1001`।

⚠️ **গ্রাহককে জানান**: "মান উন্নয়নের জন্য call রেকর্ড করা হচ্ছে"। অনেক জায়গায় না জানিয়ে রেকর্ড অপরাধ। কার্ড নম্বর বলার সময় recording বন্ধ বা mute রাখুন (System Settings → Allow Mute Recordings)।

## 19.2 কারখানার তিন ধাপ

| ধাপ | Script | প্রতি | কী করে |
|---|---|---|---|
| ১ | `AST_CRON_audio_1_move_VDonly.pl` | ৩ মিনিট | `monitor/` থেকে `monitorDONE/`-এ |
| ২ | `AST_CRON_audio_2_compress.pl` | ৩ মিনিট | wav → mp3 বা gsm |
| ৩ | `AST_CRON_audio_3_ftp.pl` | ৩ মিনিট | Archive server-এ পাঠানো |

```bash
crontab -l | grep audio
```

```
1,4,7,10,13,16,19,22,25,28,31,34,37,40,43,46,49,52,55,58 * * * * /usr/share/astguiclient/AST_CRON_audio_2_compress.pl --MP3
```

| Format | এক ঘণ্টায় আনুমানিক | মান |
|---|---|---|
| wav (8 kHz, 16 bit) | ৫৮ MB | সেরা |
| gsm | ৬ MB | চলে |
| mp3 | bitrate-এর উপর, ৭ থেকে ১৫ MB | ভালো, সব browser-এ চলে ⭐ |

⚠️ gsm অনেক browser-এ সরাসরি বাজে না। নতুন server-এ `--MP3`।

## 19.3 জায়গার হিসাব

```
agent × দিনে কথার ঘণ্টা × MB × দিন
২০    ×     ৫          × ১০ ×  ৯০  =  ৯০,০০০ MB ≈ ৯০ GB
```

`/var` ভরে গেলে শুধু recording নয়, **database-ও থেমে যায়**। তাই:

```bash
df -h /var
du -sh /var/spool/asterisk/monitorDONE
find /var/spool/asterisk/monitorDONE -type f -mtime +90 | wc -l
```

৯০ দিনের বেশি পুরনো মোছা (আগে `-print` দিয়ে দেখে তারপর):

```bash
find /var/spool/asterisk/monitorDONE -type f -mtime +90 -print | head
```

⚠️ মোছার আগে client বা আইন কতদিন রাখতে বলে জিজ্ঞেস করুন। Bank বা বীমার কাজে ৫ থেকে ৭ বছরও হতে পারে।

## 19.4 Archive server

২০+ agent হলে recording আলাদা server-এ রাখুন, dialer-এর disk শুধু শব্দে ব্যস্ত থাকুক। ViciBox 13: `vicibox` → **Install Cluster** → Archive server role, তারপর প্রতিটা dialer-এ `vicibox` → **Archive server** → IP, FTP user, password, **Archive URL** → Test → Apply।

## 19.5 খুঁজে পাওয়া

| কোথায় | কীভাবে |
|---|---|
| Lead-এর পাতা | নিচে সব recording-এর link |
| User Stats | একজন agent-এর দিনের সব |
| `recording_lookup.php` | Client-এর জন্য ছোট search পাতা |
| API `recording_lookup` | CRM থেকে ([Module 26](26-non-agent-api.md)) |

```sql
SELECT recording_id, start_time, length_in_sec, filename, location
FROM recording_log
WHERE user='1001' AND start_time >= CURDATE() ORDER BY start_time DESC LIMIT 5;
```

`location` ফাঁকা মানে এখনো ধাপ ১ বা ২ শেষ হয়নি। অনেকগুলো ফাঁকা থাকলে cron দেখুন।

## 19.6 "Recording নেই", ক্রমে

1. `recording_log`-এ row আছে? না থাকলে recording শুরুই হয়নি: campaign, user, in-group override দেখুন।
2. Row আছে, `location` ফাঁকা? `ls /var/spool/asterisk/monitor | head`: file জমে আছে মানে cron চলছে না।
3. Link-এ চাপলে 404? Server-এর **Recording Web Link** আর IP ঠিক?
4. ফাঁকা (0 সেকেন্ড) file? `soxi file.wav`, আর disk ভরা কিনা।
5. শব্দ এক পাশের? Mix ধাপ ব্যর্থ, অথবা RTP একমুখী ([Asterisk Module 10](../asterisk/10-nat-codec-and-audio-quality.md))।

## 19.7 Stereo recording

System Settings → **Allow Stereo Recordings**। বাঁ কানে agent, ডান কানে গ্রাহক। AI দিয়ে লেখায় বদলানো ([Module 33](33-ai-with-vicidial.md)) অনেক ভালো হয়, কারণ কে বলছেন বোঝা যায়। জায়গা দ্বিগুণ লাগে।

## ✅ Checkpoint

- [ ] ALLCALLS আর ALLFORCE-এর পার্থক্য জানি
- [ ] তিনটা cron ধাপ জানি
- [ ] নিজের দলের ৯০ দিনের জায়গা হিসাব করতে পারি
- [ ] Recording না পেলে পাঁচ ধাপ জানি

## 🧪 Practice

নিজের lab-এ তিনটা call record করুন। `monitor/` থেকে `monitorDONE/MP3/` পর্যন্ত একটা file কখন কোথায় যায়, `watch -n 5 'ls -lt /var/spool/asterisk/monitor* | head'` দিয়ে চোখে দেখুন।

---

[⬅ পূর্ববর্তী: Script](18-scripts-forms-fields.md) | [Course home](README.md) | [পরবর্তী: Real-time ➡](20-realtime-and-monitoring.md)
