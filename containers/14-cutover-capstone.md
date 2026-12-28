# Module 14: Cutover, Rollback ও Capstone

[⬅ পূর্ববর্তী](13-migrate-asterisk.md) | [Course home](README.md)

**Level:** Expert · **সময়:** ৩+ ঘণ্টা

## ১. Cutover-এর দিনের ছক

| ধাপ | কাজ | না হলে |
|---|---|---|
| T-7 দিন | নতুন stack পাশাপাশি চালু, copy data দিয়ে পরীক্ষা | ঠিক করুন |
| T-1 দিন | DNS TTL কম, backup ও restore পরীক্ষা | পেছান |
| T | পুরনো app/PBX বন্ধ, শেষ dump ও file sync | |
| T+ | restore, `up -d --wait`, acceptance test | rollback |
| T+ | DNS/IP নতুন host-এ | |
| T+১–২ সপ্তাহ | পুরনো VM বন্ধ রেখে সংরক্ষণ, পরে মোছা | |

## ২. Rollback

নতুন দিকে সমস্যা হলে: নতুন stack থামান, IP/DNS ফেরান, পুরনো service চালু করুন।

⚠️ Cutover-এর পরে নতুন DB-তে যা লেখা হয়েছে, পুরনোতে ফিরলে তা থাকবে না। তাই rollback-এর সময়সীমা আগে ঠিক করুন, বা নতুন data আবার dump করে ফেরান।

## ৩. Acceptance test (উদাহরণ)

```bash
curl -fsS http://localhost:8080/ && echo WEB-OK
docker compose exec -T db pg_isready -U shop -d shop
docker compose exec -T pbx asterisk -rx 'pjsip show endpoints'
docker compose ps
sudo reboot        # তারপর সব নিজে চালু হলো?
```

`curl -f` = HTTP error হলে ব্যর্থ ধরো, `-sS` = চুপচাপ, তবে error দেখাও।

## ৪. Capstone

- [ ] [KVM](../kvm/README.md) দিয়ে একটা "পুরনো" VM: nginx + app + PostgreSQL + Asterisk এক সাথে
- [ ] Inventory ও ছক পূরণ
- [ ] [Lab](labs/vm2container/README.md)-কে ভিত ধরে নিজের stack
- [ ] Data সরিয়ে count মিলানো, softphone-এ echo test
- [ ] Backup cron + restore প্রমাণ
- [ ] Cutover ও rollback দুটোই অনুশীলন
- [ ] Runbook লেখা

## ৫. Interview প্রশ্ন

| প্রশ্ন | সংক্ষিপ্ত উত্তর |
|---|---|
| Container বনাম VM? | kernel ভাগ বনাম নিজের kernel |
| দুই container নাম দিয়ে কথা বলে কীভাবে? | user-defined network-এর embedded DNS |
| `EXPOSE` বনাম `-p`? | documentation বনাম আসল publish |
| Database container-এ data? | volume + dump backup |
| VoIP-এ host network কেন? | SIP/RTP NAT সমস্যা ও অনেক port |
| Stateful service orchestrate? | storage/replication পরিকল্পনা আগে |

## ৬. এরপর

Kubernetes ([DevOps course](../devops/README.md)), GitOps, service mesh, Podman Quadlet (systemd দিয়ে container)।

---

[⬅ পূর্ববর্তী](13-migrate-asterisk.md) | [Course home](README.md)
