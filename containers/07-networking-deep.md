# Module 07: Networking গভীরে ও Troubleshooting

[⬅ পূর্ববর্তী](06-container-communication.md) | [Course home](README.md) | [পরবর্তী ➡](08-compose-deploy.md)

<!-- {% raw %} -->

**Level:** Advanced · **সময়:** ২.৫ ঘণ্টা

## ১. ভেতরে কী হয়

প্রতিটি bridge network = host-এ একটা Linux bridge (`docker0`, `br-xxxx`)। প্রতিটি container = আলাদা network namespace, আর একটা **veth pair**: এক মাথা ভেতরে `eth0`, অন্য মাথা host-এর bridge-এ (এক ধরনের virtual তার)।

```bash
ip -br link                       # docker0, br-..., veth...
sudo iptables -t nat -S | grep -i docker
```

দুটো গুরুত্বপূর্ণ NAT নিয়ম:

| নিয়ম | কাজ |
|---|---|
| `MASQUERADE` | container → বাইরে: source IP বদলে host-এর IP |
| `DNAT ... --dport 8080` | বাইরে → publish করা port: container-এর IP-তে পাঠানো |

`-t nat` = NAT table; `-S` = নিয়মগুলো command আকারে দেখাও। (নতুন Docker-এ nftables backend বেছে নিলে `nft list ruleset` দেখুন।)

## ২. নিজের subnet

LAN-এর সাথে Docker-এর IP পরিসর মিলে গেলে সংযোগ ভাঙে।

```bash
docker network create --subnet 172.30.0.0/24 --gateway 172.30.0.1 n3
```

পুরো host-এর জন্য `/etc/docker/daemon.json`:

```json
{ "default-address-pools": [ { "base": "10.200.0.0/16", "size": 24 } ] }
```

তারপর `sudo systemctl restart docker` (container থামবে)।

## ৩. macvlan: LAN-এ নিজস্ব IP

```bash
docker network create -d macvlan \
  --subnet=192.168.50.0/24 --gateway=192.168.50.1 -o parent=eth0 lan
docker run --rm --network lan --ip 192.168.50.20 alpine:3.20 ip addr show eth0
```

`-d` = driver; `parent=eth0` = কোন আসল NIC-এর উপর; `--ip` = স্থির IP। নিজের LAN-এর আসল subnet দিন, আর DHCP যেন ঐ IP না দেয়। ⚠️ host নিজে সাধারণত ঐ container-এ পৌঁছাতে পারে না, Wi-Fi ও অনেক cloud-এ কাজ করে না। `ipvlan` একই ধরনের, কিন্তু সবার MAC একটাই।

## ৪. Troubleshooting: ভেতর থেকে বাইরে

```bash
docker compose ps                       # চলছে? healthy?
docker compose logs --tail=50 app
docker compose exec app getent hosts db # DNS
docker inspect -f '{{json .NetworkSettings.Networks}}' <container>
docker run --rm -it --network container:<container> nicolaka/netshoot
```

শেষ লাইনটা ঐ container-এর network-এ ঢুকে সব tool দেয় (নিজের image-এ কিছু install করতে হয় না)। ভেতরে:

```bash
ss -tulpn              # কোন port-এ কে শুনছে, কোন ঠিকানায়
dig db
nc -vz db 5432         # port খোলা?
tcpdump -ni eth0 port 5432
```

| লক্ষণ | সম্ভাব্য কারণ |
|---|---|
| `bad address 'db'` | একই network-এ নেই, বা default bridge |
| `connection refused` | service চালু হয়নি বা `127.0.0.1`-এ শুনছে |
| timeout | firewall, ভুল subnet, internal network |
| বাইরে থেকে পৌঁছায় না | publish হয়নি, `127.0.0.1:` দেওয়া, cloud firewall |

## 🧪 Practice

`netshoot` দিয়ে `web` container-এ বসে app-এর request `tcpdump`-এ দেখুন।

<!-- {% endraw %} -->

---

[⬅ পূর্ববর্তী](06-container-communication.md) | [Course home](README.md) | [পরবর্তী ➡](08-compose-deploy.md)
