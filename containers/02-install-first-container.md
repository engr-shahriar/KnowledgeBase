# Module 02: Install ও প্রথম Container

[⬅ পূর্ববর্তী](01-concepts.md) | [Course home](README.md) | [পরবর্তী ➡](03-images-dockerfile.md)

<!-- {% raw %} -->

**Level:** Beginner · **সময়:** ১ ঘণ্টা

## ১. Install (Ubuntu)

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-v2
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
newgrp docker
docker version
docker compose version
```

| অংশ | মানে |
|---|---|
| `docker.io` | Ubuntu-র নিজের Docker package |
| `docker-compose-v2` | `docker compose` command |
| `enable --now` | boot-এ চালু + এখনই চালু |
| `usermod -aG docker` | sudo ছাড়া docker |

Docker-এর নিজের repository থেকে সর্বশেষ version চাইলে official install guide অনুসরণ করুন (package নাম `docker-ce`; দুই উৎস মেশাবেন না)। RHEL পরিবারে **Podman** আগে থেকেই আছে বা `dnf install podman`; বেশিরভাগ command একই (`podman run ...`)।

⚠️ `docker` group-এর সদস্য কার্যত root।

## ২. প্রথম web server

```bash
docker run -d --name web -p 8080:80 nginx:1.28-alpine
curl http://localhost:8080
docker ps
docker logs -f web          # বের হতে Ctrl+C
docker exec -it web sh      # ভেতরে ঢোকা; বের হতে exit
docker stop web
docker start web
docker rm -f web
```

| অংশ | মানে |
|---|---|
| `-p 8080:80` | **host** port 8080 → **container** port 80 (আগে host, পরে container) |
| `ps` | চলমান container; `ps -a` সব |
| `logs -f` | log দেখতে থাকো |
| `exec -it` | চলমান container-এ command (`-i` input, `-t` terminal) |

## ৩. Image সামলানো

```bash
docker pull postgres:16-alpine
docker images
docker image inspect nginx:1.28-alpine
docker history nginx:1.28-alpine      # কোন স্তরে কী
docker system df                      # কতটা জায়গা
docker image prune                    # নামহীন পুরনো image মোছা
```

`latest` tag-এর উপর ভরসা করবেন না; version লিখুন (`nginx:1.28-alpine`)।

## ৪. Lifecycle ও restart

```bash
docker run -d --name web --restart unless-stopped nginx:1.28-alpine
docker inspect -f '{{.State.Status}} {{.RestartCount}}' web
```

| Policy | আচরণ |
|---|---|
| `no` | আবার চালু করে না |
| `on-failure` | error-এ বন্ধ হলে |
| `always` | সবসময় |
| `unless-stopped` | আপনি নিজে বন্ধ না করলে সবসময় |

## 🧪 Practice

দুটো nginx চালান 8081 ও 8082-এ; একটার ভেতরে `index.html` বদলে পার্থক্য দেখুন। আরও বেশি basic-এর জন্য [DevOps Module 09](../devops/09-docker-basics.md)।

<!-- {% endraw %} -->

---

[⬅ পূর্ববর্তী](01-concepts.md) | [Course home](README.md) | [পরবর্তী ➡](03-images-dockerfile.md)
