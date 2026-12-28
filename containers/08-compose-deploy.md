# Module 08: Docker Compose দিয়ে Deploy

[⬅ পূর্ববর্তী](07-networking-deep.md) | [Course home](README.md) | [পরবর্তী ➡](09-production-ops.md)

**Level:** Intermediate · **সময়:** ২ ঘণ্টা

পুরো lab একটা file-এ: [compose.yml](labs/vm2container/compose.yml)।

```bash
cd containers/labs/vm2container
bash setup.sh
curl http://localhost:8080
```

| Key | মানে |
|---|---|
| `services` | কোন কোন container |
| `image` / `build` | তৈরি image, না নিজে build |
| `ports` | host:container |
| `volumes` | data ও config |
| `environment` | setting |
| `secrets` | password file আকারে `/run/secrets/`-এ |
| `healthcheck`, `depends_on` | প্রস্তুত কিনা ও ক্রম |
| `restart` | crash/reboot-এর পর আবার চালু |
| `network_mode: host` | host-এর network (এখানে PBX) |

## দৈনিক command

```bash
docker compose config              # file ঠিক আছে? চূড়ান্ত রূপ
docker compose up -d --build --wait
docker compose ps
docker compose logs -f --tail=100 app
docker compose exec db psql -U shop -d shop
docker compose restart app
docker compose pull && docker compose up -d     # নতুন image
docker compose down                # volume থাকে
```

`--wait` = healthy না হওয়া পর্যন্ত অপেক্ষা; `-T` (exec-এ) = terminal ছাড়া, script-এর জন্য।

## Secret

```yaml
secrets:
  db_password:
    file: ./secrets/db_password.txt
```

Environment variable `docker inspect`-এ দেখা যায়; file-secret তুলনায় ভালো। Compose-এর file secret আসলে bind mount, তাই host file-এর অনুমতিই কার্যকর; lab-এ folder `700`, file `644` যাতে ভেতরের non-root app পড়তে পারে। Git-এ কখনো নয় (`.gitignore`)।

## Server-এ deploy

1. Server-এ Docker install, repo clone
2. secret file তৈরি (server-এই)
3. `docker compose up -d --wait`
4. `restart: unless-stopped` + `systemctl enable docker` = reboot-এর পরও চালু
5. Update: আগে backup, তারপর নতুন tag লিখে `up -d`; সমস্যা হলে পুরনো tag-এ ফিরুন

⚠️ Database schema বদলে গেলে শুধু image ফেরালে যথেষ্ট নয়; backup থেকে restore লাগতে পারে।

## 🧪 Practice

`compose.override.yml`-এ web-এর port `127.0.0.1:9000:80` যোগ করে `docker compose config`-এ ফল দেখুন।

---

[⬅ পূর্ববর্তী](07-networking-deep.md) | [Course home](README.md) | [পরবর্তী ➡](09-production-ops.md)
