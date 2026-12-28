# Module 11: VM থেকে Container: পরিকল্পনা

[⬅ পূর্ববর্তী](10-swarm-kubernetes.md) | [Course home](README.md) | [পরবর্তী ➡](12-migrate-web-db.md)

**Level:** Intermediate → Expert · **সময়:** ২ ঘণ্টা

## ১. সবচেয়ে বড় ভুল

পুরো VM-কে একটা বিশাল image বানানো (systemd, সব service একসাথে)। চলতে পারে, কিন্তু container-এর কোনো লাভ থাকে না। VM disk সরাসরি "convert" করার কোনো ভালো বোতাম নেই; **service ধরে ধরে আবার গড়তে হয়**।

```
আগে:  VM [nginx + app + postgresql + asterisk + cron]
পরে:  web │ app │ db │ pbx │ (backup job)  — আলাদা আলাদা
```

## ২. ধাপ ১: তালিকা (inventory)

পুরনো VM-এ [collect-inventory.sh](labs/vm2container/collect-inventory.sh) চালান; এটা শুধু পড়ে:

```bash
sudo bash collect-inventory.sh > inventory.txt
```

| Command | কী জানায় |
|---|---|
| `systemctl list-units --type=service --state=running` | কোন service |
| `ss -tulpn` | কোন port, কোন program |
| `crontab -l`, `/etc/cron.d`, timers | লুকানো কাজ (অন্য user-এর cron আলাদা দেখুন: `crontab -u NAME -l`) |
| `du -sh ...` | data কত বড় |

হাতে আরও খুঁজুন: `/etc`-এর বদলানো config, `/opt`, `/usr/local`, TLS certificate, mail পাঠানো, hard-coded IP, firewall rule।

## ৩. ধাপ ২: প্রতিটার কার্ড

| প্রশ্ন | web | app | db | pbx |
|---|---|---|---|---|
| Image | nginx | নিজের build | postgres (**একই major version**) | নিজের build |
| Config | conf file | env + secret | env | `/etc/asterisk` |
| Data | static file | upload | data folder | voicemail, recording, astdb |
| Port | 80/443 | 8000 (ভেতরে) | 5432 (ভেতরে) | 5060 + RTP |
| Network | front | front+back | back | host |
| Downtime সহ্য | কম | কম | পরিকল্পিত | call-এর বাইরে |

## ৪. ধাপ ৩: ক্রম

1. সবচেয়ে সহজ ও state-হীন (web)
2. app
3. database
4. Asterisk (network সবচেয়ে জটিল)

প্রতিটার পরে পরীক্ষা। পুরনো VM চালু রাখুন যতদিন নিশ্চিত না হন।

## ৫. কোনটা VM-এ থাকবে

Hardware card বা kernel module (DAHDI), Windows, vendor শুধু VM সমর্থন করে, কিংবা খুব বড় সংবেদনশীল database যার দল container চেনে না। মিশ্র ব্যবস্থাও ঠিক আছে।

## ৬. শুরুর আগে checklist

- [ ] VM-এর snapshot **ও** আলাদা backup
- [ ] Acceptance test-এর তালিকা ("login হয়", "600-এ echo শোনা যায়")
- [ ] Rollback কীভাবে, কে সিদ্ধান্ত নেবে
- [ ] DNS TTL আগে থেকে কমানো

## 🧪 Practice

নিজের যেকোনো VM-এর inventory বানিয়ে উপরের ছকটা পূরণ করুন।

---

[⬅ পূর্ববর্তী](10-swarm-kubernetes.md) | [Course home](README.md) | [পরবর্তী ➡](12-migrate-web-db.md)
