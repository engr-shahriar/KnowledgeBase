# Module 09: Production: Security, সীমা, Log, Monitoring

[⬅ পূর্ববর্তী](08-compose-deploy.md) | [Course home](README.md) | [পরবর্তী ➡](10-swarm-kubernetes.md)

<!-- {% raw %} -->

**Level:** Advanced · **সময়:** ২ ঘণ্টা

## ১. নিরাপদ run

```bash
docker run -d --name safe --memory 256m --cpus 1 --pids-limit 100 \
  --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges \
  alpine:3.20 sleep 600
```

| Option | মানে |
|---|---|
| `--memory`, `--cpus` | সীমা; একজন সবার RAM খাবে না |
| `--pids-limit` | fork bomb ঠেকানো |
| `--read-only` + `--tmpfs` | filesystem লেখা বন্ধ, `/tmp` বাদে |
| `--cap-drop ALL` | বাড়তি kernel ক্ষমতা বাদ; দরকারটা `--cap-add` |
| `no-new-privileges` | setuid দিয়ে ক্ষমতা বাড়ানো বন্ধ |

Compose-এ: `mem_limit`, `cpus`, `pids_limit`, `read_only`, `cap_drop`, `security_opt`। nginx, postgres-এর মতো image-এর কিছু capability ও লেখার folder লাগে, তাই একটা একটা করে যোগ করে পরীক্ষা করুন।

⚠️ `--privileged` ও `/var/run/docker.sock` mount মানে কার্যত host-এর root। পুরোটা: [Hardening Module 28](../hardening/28-container-hardening.md)।

## ২. Log

Default log file অসীম বড় হতে পারে। `/etc/docker/daemon.json`:

```json
{ "log-driver": "json-file", "log-opts": { "max-size": "10m", "max-file": "3" } }
```

restart-এর পর **নতুন** container-এ কার্যকর। App stdout-এ log লিখুক।

## ৩. Monitoring

```bash
docker stats --no-stream
docker events --since 1h
docker inspect -f '{{.State.OOMKilled}}' <container>
```

বড় পরিসরে cAdvisor + Prometheus + Grafana ([DevOps Module 20](../devops/20-monitoring-prometheus-grafana.md))। মনে রাখুন: `unhealthy` হলে Docker নিজে restart করে **না**; alert দিন।

## ৪. Image নিরাপত্তা

Official image, নির্দিষ্ট version, নিয়মিত rebuild (`docker compose build --pull`), আর scan (`trivy image shop-app:1.0`)।

## ৫. Backup

Lab-এর [backup.sh](labs/vm2container/backup.sh) `pg_dump` ও PBX folder নেয়। cron:

```bash
30 2 * * * cd /opt/vm2container && bash backup.sh >> /var/log/vm2c-backup.log 2>&1
```

Backup অন্য machine-এ পাঠান আর **restore পরীক্ষা** করুন:

```bash
f=$(ls -d backup/* | tail -1)
docker compose exec -T db createdb -U shop restore_test
docker compose exec -T db pg_restore -U shop -d restore_test --no-owner < $f/shop.dump
docker compose exec -T db psql -U shop -d restore_test -tAc 'select n from visits'
docker compose exec -T db dropdb -U shop restore_test
```

## 🧪 Practice

`--memory 64m` দিয়ে বেশি RAM খাওয়া script চালিয়ে `OOMKilled` দেখুন।

<!-- {% endraw %} -->

---

[⬅ পূর্ববর্তী](08-compose-deploy.md) | [Course home](README.md) | [পরবর্তী ➡](10-swarm-kubernetes.md)
