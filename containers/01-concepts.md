# Module 01: Container আসলে কী: VM, namespace, cgroup

[Course home](README.md) | [পরবর্তী ➡](02-install-first-container.md)

<!-- {% raw %} -->

**Level:** Beginner · **সময়:** ১ ঘণ্টা

## ১. সমস্যা

একটা VM-এ web server, database আর Asterisk একসাথে। একটার library update করতে গিয়ে আরেকটা ভাঙে, নতুন server-এ হুবহু একই জিনিস বানাতে দিন লেগে যায়।

**Container** = app আর তার দরকারি সব file (library, config-এর default) একটা প্যাকেটে, যেটা যেকোনো Linux host-এ একইভাবে চলে।

**উপমা:** VM হলো আলাদা বাড়ি (নিজের ভিত = kernel)। Container হলো একই বাড়ির আলাদা ঘর: দরজা আলাদা, কিন্তু ভিত ভাগাভাগি।

| | VM | Container |
|---|---|---|
| Kernel | প্রত্যেকের নিজের | host-এর একটাই |
| চালু হতে | দশ সেকেন্ড বা বেশি | সাধারণত কয়েক সেকেন্ডের কম |
| আকার | GB | MB |
| Isolation | শক্ত | তুলনায় হালকা |
| ভেতরে | পুরো OS, অনেক service | সাধারণত **একটা** প্রধান process |

## ২. ভেতরের জাদু: তিনটা Linux feature

| Feature | কাজ | উপমা |
|---|---|---|
| **namespace** | process কী **দেখবে** আলাদা করে (PID, network, filesystem, hostname) | ঘরের দেয়াল |
| **cgroup** | কতটা CPU/RAM **খেতে পারবে** | মিটার |
| **overlay filesystem** | image-এর স্তরের উপর লেখার পাতলা স্তর | tracing paper |

Container কোনো ছোট VM নয়; host-এ এটা সাধারণ process। চালিয়ে দেখুন:

```bash
docker run -d --name demo alpine:3.20 sleep 300
ps aux | grep '[s]leep 300'      # host থেকেও process দেখা যাচ্ছে
docker exec demo ps              # ভেতর থেকে সেটাই PID 1
docker rm -f demo
```

| অংশ | মানে |
|---|---|
| `run` | নতুন container বানিয়ে চালাও |
| `-d` | পেছনে (detached) |
| `--name demo` | নাম |
| `alpine:3.20` | image : tag |
| `sleep 300` | ভেতরে কোন command |
| `rm -f` | চালু থাকলেও জোর করে মুছো |

## ৩. শব্দগুলো

| শব্দ | মানে |
|---|---|
| **Image** | read-only রেসিপি-সহ প্যাকেট |
| **Container** | image থেকে চালু হওয়া জিনিস |
| **Registry** | image রাখার গুদাম (Docker Hub, ghcr.io) |
| **Volume** | container মুছলেও থাকে এমন data |
| **Docker / Podman** | container চালানোর tool |
| **Compose** | অনেক container এক file-এ |
| **Swarm / Kubernetes** | অনেক host-এ container |

## ৪. কখন container, কখন VM

- Web app, API, worker, cache: container খুব ভালো
- Database: চলে, কিন্তু volume, backup আর tuning-এ যত্ন লাগে
- Asterisk/VoIP: চলে, network-এ যত্ন লাগে ([Module 13](13-migrate-asterisk.md))
- অন্য kernel, Windows, বা kernel module (যেমন DAHDI) দরকার: VM-ই রাখুন ([KVM course](../kvm/README.md))

## 🧪 Practice

উপরের `demo` চালিয়ে `docker inspect -f '{{.State.Pid}}' demo` দিয়ে host PID বের করুন।

<!-- {% endraw %} -->

---

[Course home](README.md) | [পরবর্তী ➡](02-install-first-container.md)
