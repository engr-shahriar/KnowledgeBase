# Module 19: একটা কাজের শুরু থেকে শেষ: ৪ দিনের পূর্ণ গল্প

[⬅ পূর্ববর্তী: Fixed-price কাজ](18-fixed-price.md) | [Course home](README.md) | [পরবর্তী: ঝামেলা, Feedback ও Job Success Score ➡](20-problems-feedback-jss.md)

**Level:** Delivery · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 19.1 কাজটা

এই গল্পের মানুষ ও server কল্পিত, কিন্তু ধাপগুলো বাস্তব কাজের মতোই।

> **Client:** Emma, UK, ছোট বইয়ের দোকান
> **কাজ:** WordPress site পুরনো hosting থেকে নতুন Ubuntu VPS-এ
> **দাম:** $১১০ fixed, ২ milestone ($৫০ + $৬০)

---

## 19.2 দিন ০: মেলানো ও শুরু

রহিম offer মেলাল, milestone ১ **Funded** দেখল, Accept করল, আর Module 16-এর প্রথম message পাঠাল। Computer-এ folder:

```
clients/
└── emma-bookshop/
    ├── 01-notes.md        ← প্রতিটা সিদ্ধান্ত, তারিখসহ
    ├── 02-access.txt      ← শুধু "কোথায় আছে", password নয়
    ├── 03-before/         ← আগের screenshot, গতি
    ├── 04-work/
    └── 05-handover/       ← শেষ report
```

---

## 19.3 দিন ১: আগে দেখা, পরে ছোঁয়া

```bash
df -h                          # disk কত ভরা
free -h                        # RAM
systemctl --failed             # কোন service মরা
sudo du -sh /var/www/bookshop  # site কত বড়
```

তারপর backup, **এবং backup খুলে দেখা**:

```bash
mysqldump --single-transaction bookshop | gzip > bookshop-db.sql.gz
sudo tar czf bookshop-files.tar.gz -C /var/www bookshop
sha256sum bookshop-*.gz > checksums.txt
gunzip -t bookshop-db.sql.gz && echo "backup file OK"
```

(`mysqldump`-এর login তথ্য `~/.my.cnf`-এ, command-এ নয়, নইলে history-তে থেকে যায়।)

**দিনের শেষে:**

> Hi Emma, day 1 done. Backup is ready and tested. Good news: your site is only 3 GB. One thing I found: 4 plugins have not been updated for 2 years. I will not touch them without asking. Tomorrow: the copy on the new server.

---

## 19.4 দিন ২: নতুন server, গোপনে

নতুন VPS-এ firewall, SSH key, Nginx, PHP, database, তারপর কপি। আসল domain-এ হাত না দিয়ে পরীক্ষা, নিজের computer-এর `hosts` file-এ:

```
198.51.100.20   www.emma-bookshop.example
```

এখন শুধু রহিমের computer নতুন server দেখছে, বাকি দুনিয়া পুরনোটা।

পরীক্ষার তালিকা:

| পরীক্ষা | ফল |
|---|---|
| ৫টা পাতা খোলে | ✅ |
| Test অর্ডার | ❌ Email যায় না |
| Admin login | ✅ |
| মোবাইলে দেখা | ✅ |

Email সমস্যা! রহিম লুকাল না। কারণ পেল (নতুন server-এ mail পাঠানোর ব্যবস্থা নেই), SMTP plugin দিয়ে সারাল, আবার পরীক্ষা করল। তারপর milestone ১ **Submit Work for Payment** দিয়ে জমা, সাথে আগে-পরে screenshot। Emma approve করল, milestone ২ Fund করল।

---

## 19.5 দিন ৩: বদলের রাত

আগেই DNS-এর TTL ৩০০ সেকেন্ড করা ছিল, যাতে বদল দ্রুত ছড়ায়।

```
রাত ৪:০০ (London রাত ১০টা) পুরনো site maintenance mode
রাত ৪:০১ শেষ database কপি
রাত ৪:০৫ DNS বদল
রাত ৪:০৬ SSL certificate
রাত ৪:১০ অর্ডার পরীক্ষা ✅
ফেরার পথ: সমস্যা হলে DNS আবার পুরনো ঠিকানায় (পুরনো server ৭ দিন চালু)
```

⭐ **ফেরার পথ (rollback) না লিখে কখনো production-এ হাত দেবেন না।**

---

## 19.6 দিন ৪: হস্তান্তর

২৪ ঘণ্টা দেখার পর এক পাতার report (ছাঁচ: [`templates/handover-report.md`](templates/handover-report.md)):

```
WHAT CHANGED     Old hosting → new Ubuntu 24.04 VPS
RESULT           Load time 8.2 s → 1.9 s. Downtime: 10 minutes
BACKUP           Every night 2 AM, kept 14 days. Restore steps: page 2
PLEASE DO        1. Change your admin password
                 2. Remove my user: sudo deluser rahim
                 3. Cancel old hosting after 7 days
NOT DONE         4 old plugins need updates. I can do this for $40.
```

শেষ লাইনটা দেখুন: এটাই **পরের কাজের বীজ**, চাপ ছাড়া।

তারপর milestone ২ জমা, approve, আর feedback-এর ভদ্র অনুরোধ (Module 20)।

---

## 19.7 এই গল্পে যা শিখলাম

| অভ্যাস | কোথায় |
|---|---|
| আগে দেখা, backup, তারপর কাজ | দিন ১ |
| প্রতিদিন ছোট খবর | প্রতিদিন |
| সমস্যা লুকানো নয় | দিন ২ |
| জমা বোতাম দিয়ে | দিন ২, ৪ |
| ফেরার পথ | দিন ৩ |
| Report + পরের কাজের বীজ | দিন ৪ |

**অন্য niche-এও একই ছন্দ:** Data entry হলে "আগে ২০ সারি নমুনা দেখান, তারপর বাকি"। Design হলে "আগে ২টা খসড়া, পরে চূড়ান্ত"। VoIP হলে "আগে test extension, পরে আসল number"।

---

## 🧪 আজকের কাজ

নিজের laptop বা VM-এ এই কাজটা সত্যিই করুন: এক WordPress থেকে আরেকটায়, ঘড়ি ধরে, report সহ। এটাই আপনার পরের portfolio নমুনা।

---

[⬅ পূর্ববর্তী: Fixed-price কাজ](18-fixed-price.md) | [Course home](README.md) | [পরবর্তী: ঝামেলা, Feedback ও Job Success Score ➡](20-problems-feedback-jss.md)
