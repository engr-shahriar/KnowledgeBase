# Module 04: Data: Volume ও Bind mount

[⬅ পূর্ববর্তী](03-images-dockerfile.md) | [Course home](README.md) | [পরবর্তী ➡](05-networking-basics.md)

**Level:** Beginner → Intermediate · **সময়:** ১ ঘণ্টা

⚠️ Container মুছলে তার ভেতরের লেখা সব হারায়। রাখতে হলে বাইরে রাখুন।

| ধরন | লেখা | কখন |
|---|---|---|
| **Named volume** | `-v dbdata:/var/lib/postgresql/data` | database, app data |
| **Bind mount** | `-v ./web/default.conf:/etc/nginx/conf.d/default.conf:ro` | config, development |
| **tmpfs** | `--tmpfs /tmp` | অস্থায়ী, RAM-এ |

```bash
docker volume create dbdata
docker run -d --name db -e POSTGRES_PASSWORD=ChangeMe \
  -v dbdata:/var/lib/postgresql/data postgres:16-alpine
docker rm -f db                 # container গেল
docker volume ls                # data রয়ে গেছে
docker volume inspect dbdata
```

`-v উৎস:গন্তব্য[:ro]`। উৎস `/` বা `.` দিয়ে শুরু হলে bind mount, নাহলে volume-এর নাম। `-e` = environment variable।

⚠️ বড় version-এর image-এ data folder-এর জায়গা বদলাতে পারে (PostgreSQL 18 image থেকে `/var/lib/postgresql`); upgrade-এর আগে image-এর documentation দেখুন, আর major version বদলাতে dump/restore বা `pg_upgrade` লাগে।

## Volume-এর backup ও restore

```bash
docker run --rm -v dbdata:/data:ro -v "$PWD":/backup alpine:3.20 \
  tar czf /backup/dbdata.tar.gz -C /data .

docker volume create dbdata2
docker run --rm -v dbdata2:/data -v "$PWD":/backup:ro alpine:3.20 \
  tar xzf /backup/dbdata.tar.gz -C /data
```

`--rm` = কাজ শেষে container মুছে যাক; `tar czf` = compress করে pack, `xzf` = খোলা; `-C /data` = আগে ঐ folder-এ যাও।

⚠️ চালু database-এর file এভাবে কপি করলে নষ্ট copy হতে পারে। হয় container বন্ধ করুন, নয় `pg_dump` ব্যবহার করুন।

`docker compose down` volume রাখে; `docker compose down -v` **volume-ও মোছে**।

## Permission

Container-এর user ID দিয়ে host file-এর অনুমতি ঠিক হয়। "Permission denied" হলে `docker exec db id` দিয়ে UID দেখে bind করা folder-এ `sudo chown -R UID:GID folder`। SELinux host-এ mount-এর শেষে `:Z`।

## 🧪 Practice

Volume-সহ Postgres-এ table বানান, container মুছে আবার চালিয়ে data দেখুন।

---

[⬅ পূর্ববর্তী](03-images-dockerfile.md) | [Course home](README.md) | [পরবর্তী ➡](05-networking-basics.md)
