# Module 06: Container-এর মধ্যে যোগাযোগ

[⬅ পূর্ববর্তী](05-networking-basics.md) | [Course home](README.md) | [পরবর্তী ➡](07-networking-deep.md)

**Level:** Intermediate · **সময়:** ২ ঘণ্টা

## ১. Front ও back network: lab-এর নকশা

```
browser ── :8080 ── web(nginx) ── front ── app ── back (internal) ── db
```

`db` শুধু `back`-এ, আর `back` **internal** (বাইরে যাওয়া/আসা নেই)। তাই web hack হলেও database-এ সরাসরি পৌঁছানো যায় না।

```yaml
services:
  web:
    networks: [front]
  app:
    networks: [front, back]
  db:
    networks: [back]
networks:
  front:
  back:
    internal: true
```

যাচাই ([lab](labs/vm2container/README.md) চালু রেখে):

```bash
docker compose exec web ping -c1 app     # সফল
docker compose exec web ping -c1 db      # ping: bad address 'db'
docker compose exec app python -c "import socket;print(socket.gethostbyname('db'))"
```

## ২. হাতে network যোগ-বিয়োগ

```bash
docker network create n1
docker network create n2
docker run -d --name aa --network n1 alpine:3.20 sleep 600
docker network connect n2 aa        # এখন দুই interface: eth0, eth1
docker exec aa ip addr
docker network disconnect n2 aa
```

## ৩. অন্য যোগাযোগ পদ্ধতি

| পদ্ধতি | কীভাবে | উদাহরণ |
|---|---|---|
| TCP/HTTP নাম দিয়ে | সবচেয়ে সাধারণ | app → `db:5432` |
| একই network namespace | `--network container:aa`, `localhost`-এ কথা | sidecar, debugging |
| Shared volume | একজন লেখে, আরেকজন পড়ে | recording file → uploader |
| Message queue | Redis, RabbitMQ | দেরিতে হওয়া কাজ |

## ৪. আগে তৈরি হওয়া মানে প্রস্তুত নয়

```yaml
  app:
    depends_on:
      db:
        condition: service_healthy
  db:
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -h 127.0.0.1 -U shop -d shop"]
      interval: 5s
      retries: 10
```

`condition: service_healthy` = db সত্যিই সাড়া দিলে তবেই app চালু। তবু app-এ **retry** থাকা উচিত; চলার মাঝে db restart হতে পারে। Lab-এর app প্রতি request-এ নতুন connection নেয়, আর db বন্ধ থাকলে 503 দেয়।

## 🧪 Practice

`docker compose stop db` দিয়ে `curl -i localhost:8080` দেখুন, তারপর `start db`।

---

[⬅ পূর্ববর্তী](05-networking-basics.md) | [Course home](README.md) | [পরবর্তী ➡](07-networking-deep.md)
