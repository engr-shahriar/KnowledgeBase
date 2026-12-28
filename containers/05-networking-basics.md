# Module 05: Container Networking: শুরু

[⬅ পূর্ববর্তী](04-volumes-data.md) | [Course home](README.md) | [পরবর্তী ➡](06-container-communication.md)

**Level:** Beginner → Intermediate · **সময়:** ২ ঘণ্টা

## ১. তিনটা প্রশ্ন সবসময় আলাদা করুন

| প্রশ্ন | উত্তর |
|---|---|
| Container → internet? | সাধারণত যায় (NAT দিয়ে) |
| Container ↔ container? | একই user-defined network-এ থাকলে, **নাম দিয়ে** |
| বাইরে থেকে → container? | port **publish** (`-p`) করলে |

## ২. Network driver

| Driver | কী | কখন |
|---|---|---|
| `bridge` | host-এর ভেতরে private network | প্রায় সবসময় |
| `host` | host-এর network সরাসরি, আলাদা নয় | অনেক port / সর্বোচ্চ গতি (VoIP) |
| `none` | network নেই | বিচ্ছিন্ন কাজ |
| `macvlan` / `ipvlan` | LAN-এ নিজস্ব IP | পুরনো পদ্ধতির app |
| `overlay` | অনেক host জুড়ে | Swarm |

```bash
docker network ls
docker network inspect bridge
```

## ৩. Default bridge বনাম নিজের bridge

Default `bridge`-এ নাম দিয়ে খোঁজা যায় **না**। তাই নিজের network বানান:

```bash
docker network create shopnet
docker run -d --name db --network shopnet -e POSTGRES_PASSWORD=ChangeMe postgres:16-alpine
docker run --rm --network shopnet postgres:16-alpine pg_isready -h db
```

`--network shopnet` = এই network-এ যোগ; `-h db` = `db` নামের container। Docker-এর ভেতরের DNS (127.0.0.11) নামকে IP বানায়।

```
[app] ──┐
        ├── shopnet (172.x.x.0/16) ── gateway ── NAT ── LAN/internet
[db] ───┘
```

## ৪. Port publish

```bash
docker run -d -p 8080:80 nginx:1.28-alpine              # সব interface
docker run -d -p 127.0.0.1:8081:80 nginx:1.28-alpine    # শুধু এই host থেকে
docker run -d -p 5060:5060/udp my-sip-image             # UDP
docker port <container>
```

⚠️ `-p` করা port অনেক সময় **ufw-র নিয়ম পাশ কাটিয়ে** খোলা থাকে, কারণ Docker নিজে NAT/forward rule বসায়। শুধু ভেতরে লাগলে publish করবেন না, বা `127.0.0.1:` দিন। বিস্তারিত: [Hardening Module 20](../hardening/20-firewall-choice-docker-cloud.md)।

## ৫. সবচেয়ে সাধারণ ভুল: `localhost`

Container-এর ভেতরে `localhost` মানে **ঐ container নিজে**, host বা অন্য container নয়।

| কোথায় যেতে চান | ঠিকানা |
|---|---|
| অন্য container | তার নাম (`db`) |
| host-এর service | `--add-host host.docker.internal:host-gateway` দিয়ে `host.docker.internal` |

আর app-কে ভেতরে `0.0.0.0`-তে listen করতে হবে, `127.0.0.1`-এ করলে publish করা port কাজ করবে না।

## 🧪 Practice

একই network ছাড়া ও একই network-এ `ping` করে পার্থক্য দেখুন।

---

[⬅ পূর্ববর্তী](04-volumes-data.md) | [Course home](README.md) | [পরবর্তী ➡](06-container-communication.md)
