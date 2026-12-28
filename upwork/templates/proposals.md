# ১০টা পূর্ণ proposal নমুনা

[ছাঁচের তালিকা](README.md) · সূত্র: [Module 12](../12-proposal-writing.md)

⚠️ এগুলো **ধরন** শেখার জন্য। অভিজ্ঞতার লাইন আপনার সত্যি না হলে বদলান।

## ১. Server migration

> **Job:** Move WordPress to new Ubuntu VPS. Nginx, SSL, daily backup. Say "Tiger". $120

```
Tiger. Your 4 GB site can move with about 5 minutes of downtime.

1. Copy everything to the new VPS (your old site stays online)
2. You test it on a private link
3. We switch the domain at a quiet hour, then add SSL and nightly backup

I moved my own demo shop this way. The one-page report is attached.
$120, ready in 2 days, plus 7 days of free fixes.

Do you already have the new VPS, or should I suggest one?
```

## ২. জরুরি মেরামত

> **Job:** Website shows 502 Bad Gateway. Urgent!

```
A 502 usually means Nginx is fine but the app behind it (PHP or Node)
stopped, often because of memory. I can check this in 10 minutes.

I will read the logs first, tell you the cause, then fix it and add a
restart rule so it does not stay down at night again.

I am online now. $40 fixed.
Did it start after an update, or suddenly?
```

## ৩. Security

> **Job:** Server was hacked, need cleaning and hardening

```
Sorry, that is a bad day. Please do not delete anything yet: the logs
tell us how they got in, and without that it can happen again.

1. Isolate the server and save the evidence
2. Find the entry point
3. Rebuild clean from a good backup (safer than cleaning)
4. Firewall, SSH keys, updates, and a short report

I practice this on my own lab; a sample report is in my portfolio.
I suggest a first milestone of $60 for steps 1 and 2, so you know the
real situation before you spend more.

Do you have a backup from before the hack?
```

## ৪. VoIP

> **Job:** FreePBX one-way audio for remote phones

```
One-way audio with remote phones is nearly always NAT: the phone tells
the server its private address, so the sound has nowhere to go.

I will record one test call with sngrep, show you where the audio stops,
then fix the external address, RTP ports and phone settings.

$50 fixed. Usually one session of about 1 to 2 hours.
Are the remote phones on home internet, and which FreePBX version?
```

## ৫. Docker / CI

> **Job:** Dockerize Node.js app and set up GitHub Actions

```
You can have "push to main, live in a few minutes" with a safe way back.

Milestone 1 ($80): small Dockerfile + Compose, runs on your laptop
Milestone 2 ($100): GitHub Actions: test, build, deploy, rollback step

My demo repo with the same setup is in my portfolio. You will also get a
README, so your team does not depend on me.

Where do you deploy today: a VPS, or a cloud service?
```

## ৬. Automation

> **Job:** Send leads from Gmail to Google Sheets and Slack

```
Every lead email can be in your Sheet and in Slack within a minute.

I would build it in n8n: read the email, pick out name, phone and
request, check for duplicates, then save and notify. If something cannot
be read, it goes to a "please check" list, so no lead is lost.

$90, ready in 3 days, with a short video that shows how to change it.
Could you share one sample email with the personal details removed?
```

## ৭. Data entry

> **Job:** 300 PDF invoices to Excel

```
300 invoices, all in one clean sheet, with totals that match.

I first do 10 invoices and send them today, so you can check the columns.
Then the rest in 3 days. Every row gets the file name, and I check that
items add up to the total. Any that do not match go in a separate list.

$75 fixed.
Do you need the item lines, or only the total of each invoice?
```

## ৮. মাসিক দেখাশোনা

> **Job:** Part-time Linux admin, 5 hrs/week, long term

```
Five hours a week is enough to keep a few servers updated, backed up and
quiet, if the first two weeks go into finding the weak points.

Week 1: check all servers, list the risks (you get the list)
Week 2: fix the top 3, set up monitoring
After that: updates, restore tests, and a one-page report every Friday

$14/hour. I am online 2 PM to 10 PM Dhaka time, which covers the UK day.
How many servers, and which one worries you most?
```

## ৯. ছোট প্রথম কাজ

> **Job:** Install SSL on my site, $20

```
I can add a free SSL certificate today, with automatic renewal, and make
sure old http links go to https.

$20, about 1 hour. I will show you the green result in three browsers.
Is your site on a VPS or on shared hosting (cPanel)?
```

## ১০. অভিজ্ঞতা কম, সৎভাবে

> **Job:** Set up Grafana dashboards for 5 servers

```
You want one screen that shows if your 5 servers are healthy. I can build
that with Prometheus and Grafana.

To be honest: I have done this for 3 servers in my own lab, not yet for a
client. So I suggest a small start: 1 server for $30. You look at it, and
only if you like it we add the other 4 for $80.

My lab dashboard is in my portfolio.
Which matters more to you: alerts by email, or the screen on the wall?
```

## পাঠানোর আগে ৬ প্রশ্ন

- [ ] প্রথম ২ লাইনে client-এর সমস্যা?
- [ ] গোপন শব্দ বা প্রশ্নের উত্তর দিয়েছি?
- [ ] ১৫০ শব্দের নিচে?
- [ ] সব কথা সত্যি?
- [ ] শেষে একটা সহজ প্রশ্ন?
- [ ] Phone, email বা বাইরের যোগাযোগ নেই?
