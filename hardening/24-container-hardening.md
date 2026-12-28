# Module 24: Container Hardening: Docker ও Podman

[⬅ পূর্ববর্তী: VPN, Bastion ও Zero Trust](23-vpn-bastion-zero-trust.md) | [Course home](README.md) | [পরবর্তী: Logging ও auditd ➡](25-logging-auditd.md)

**Level:** Advanced · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 24.1 Container মানে VM নয়

VM = আলাদা বাড়ি। Container = একই বাড়ির আলাদা ঘর, **kernel একটাই**। ঘরের দেয়াল পাতলা; kernel-এ ফুটো থাকলে এক ঘর থেকে পুরো বাড়ি। তাই host-এর kernel update container-এর নিরাপত্তারও প্রথম শর্ত।

---

## 24.2 তিন মারাত্মক ভুল ⚠️⭐

| ভুল | কেন ভয়ংকর |
|---|---|
| `-v /var/run/docker.sock:/var/run/docker.sock` | এই socket = host-এর root। Container hack = server শেষ |
| `--privileged` | ঘরের দেয়ালই তুলে দিলেন |
| `-p 5432:5432` | পুরো দুনিয়ার জন্য খোলা, ufw-ও থামায় না (Module 16) |

আর: কাউকে `docker` group-এ দেওয়া মানে **root দেওয়া**। `docker run -v /:/host ...` দিয়ে সে সব পড়তে পারে।

---

## 24.3 নিরাপদ docker run, এক এক option

```bash
docker run -d --name web \
  --user 10001:10001 \
  --read-only --tmpfs /tmp:rw,noexec,nosuid,size=64m \
  --cap-drop ALL \
  --security-opt no-new-privileges \
  --memory 512m --cpus 1 --pids-limit 200 \
  -p 127.0.0.1:8080:8080 \
  myapp:1.4.2
```

| Option | মানে |
|---|---|
| `--user 10001:10001` | ভেতরেও root নয় |
| `--read-only` | নিজের file বদলাতে পারবে না; hacker tool বসাতে পারে না |
| `--tmpfs /tmp:...` | লেখার ছোট খাতা, RAM-এ |
| `--cap-drop ALL` | সব বিশেষ ক্ষমতা বাদ। লাগলে একটা ফেরত: `--cap-add NET_BIND_SERVICE` |
| `no-new-privileges` | SUID দিয়ে বড় হওয়া বন্ধ |
| `--memory --cpus --pids-limit` | একাই সব খেয়ে ফেলবে না |
| `-p 127.0.0.1:...` | শুধু host-এর ভেতর থেকে |
| `myapp:1.4.2` | `latest` নয়, নির্দিষ্ট version |

Compose-এ:

```yaml
services:
  web:
    image: myapp:1.4.2
    user: "10001:10001"
    read_only: true
    tmpfs: ["/tmp:rw,noexec,nosuid,size=64m"]
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    mem_limit: 512m
    pids_limit: 200
    ports: ["127.0.0.1:8080:8080"]
    networks: [front, back]
  db:
    image: postgres:18
    environment:
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    secrets: [db_password]
    networks: [back]
networks:
  front:
  back:
    internal: true
secrets:
  db_password:
    file: ./db_password.txt
```

`internal: true`: `back` network থেকে internet-এ যাওয়ার রাস্তাই নেই। Database hack হলেও data বের করা কঠিন।

---

## 24.4 Image: ভেতরে কী আছে?

```dockerfile
FROM python:3.13-slim
RUN useradd --uid 10001 --no-create-home app
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
USER 10001
CMD ["python", "server.py"]
```

- ছোট base (`-slim`, distroless) = কম জিনিস = কম ফুটো
- `USER` লাইন ভুলবেন না
- `.dockerignore`-এ `.git`, `.env`
- Secret কখনো `ENV` বা `COPY`-তে নয়; `docker history` সব দেখিয়ে দেয়

ফুটো খোঁজা:

```bash
docker scout quickview myapp:1.4.2      # বা grype / trivy
```

💡 Scanner নিজেও supply chain-এর অংশ। CI-তে scanner ও GitHub Action নির্দিষ্ট version/commit SHA-তে বাঁধুন।

সপ্তাহে একবার image নতুন করে build করুন; base image-এর security patch শুধু rebuild-এই আসে।

---

## 24.5 Daemon-এর সেটিং

`/etc/docker/daemon.json`:

```json
{
  "icc": false,
  "no-new-privileges": true,
  "live-restore": true,
  "userland-proxy": false,
  "log-driver": "json-file",
  "log-opts": { "max-size": "10m", "max-file": "3" }
}
```

| লাইন | মানে |
|---|---|
| `icc: false` | default bridge-এর container-রা একে অন্যের সাথে কথা বলবে না |
| `live-restore` | Docker restart হলেও container চলবে (Swarm-এ নয়) |
| `log-opts` | log disk ভরাবে না |

```bash
sudo dockerd --validate --config-file /etc/docker/daemon.json
sudo systemctl restart docker
```

---

## 24.6 Rootless: সবচেয়ে বড় লাফ ⭐

Docker daemon নিজেই root। **Podman** বা **rootless Docker** সাধারণ user হয়ে চলে: container ভেঙে বের হলেও hacker পায় এক সাধারণ user।

```bash
sudo apt install podman
podman run --rm docker.io/library/alpine id          # ভেতরে root দেখায়
ps -eo user,cmd | grep conmon                        # বাইরে আপনি
```

---

## 24.7 Kubernetes হলে (সংক্ষেপে)

Namespace-এ Pod Security `restricted`, NetworkPolicy দিয়ে default deny, RBAC-তে `cluster-admin` বিলাবেন না, API server ও etcd internet-এ নয়। বিস্তারিত [DevOps course](../devops/README.md)-এ।

---

## ✅ Checkpoint

- [ ] docker.sock ও docker group = root
- [ ] নিরাপদ `docker run`-এর প্রতিটা option
- [ ] `internal: true` network
- [ ] Rootless-এর লাভ

## 🧪 Practice

1. VM-এ `docker run --rm -v /:/host alpine cat /host/etc/shadow` চালিয়ে নিজে দেখুন docker group মানে কী।
2. nginx-কে `--read-only --cap-drop ALL` দিয়ে চালানোর চেষ্টা করুন, একটা একটা করে যা লাগে ফেরত দিন। (ইঙ্গিত: `nginxinc/nginx-unprivileged`।)
3. নিজের একটা image scan করে সবচেয়ে গুরুতর ফুটোটা base update দিয়ে সারান।

---

[⬅ পূর্ববর্তী: VPN, Bastion ও Zero Trust](23-vpn-bastion-zero-trust.md) | [Course home](README.md) | [পরবর্তী: Logging ও auditd ➡](25-logging-auditd.md)
