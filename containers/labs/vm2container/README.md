# Lab: এক VM-এর সব service → container

একটা পুরনো VM-এ যা থাকে (web + app + database + Asterisk), তার ছোট container রূপ।

| Service | কী | Network |
|---|---|---|
| web | nginx reverse proxy, port 8080 | front |
| app | Python demo app | front, back |
| db | PostgreSQL 16 | back (internal) |
| pbx | Asterisk (Ubuntu package) | host |

```bash
bash setup.sh                 # secret বানায়, build করে, চালু করে
curl http://localhost:8080    # Visit number 1
bash backup.sh
docker compose down           # data থাকে
docker compose down -v        # ⚠️ data-ও মোছে
```

- PBX: host-এর `5060/udp` ফাঁকা থাকতে হবে। Extension `6001`, password `ChangeMe-6001` (শুধু lab), `600` = echo test। Internet-এ খোলা server-এ চালানোর আগে password ও firewall ঠিক করুন।
- `collect-inventory.sh` পুরনো VM-এ চালানোর script।

Ubuntu 24.04-এ পরীক্ষিত: page ও counter, `down`/`up`-এর পর data, db বন্ধে 503, backup ও database restore, SIP register।
