# Containers: Networking ও VM থেকে Container Migration (শূন্য থেকে Expert)

> Container চালানো ও deploy, container-দের যোগাযোগ ও network, আর একটা চলমান VM-এর web, database ও Asterisk-কে container-এ রূপান্তর।

## Module তালিকা

| # | Module |
|---|---|
| 01 | [Container আসলে কী: VM, namespace, cgroup](01-concepts.md) |
| 02 | [Install ও প্রথম Container](02-install-first-container.md) |
| 03 | [Image ও Dockerfile](03-images-dockerfile.md) |
| 04 | [Data: Volume ও Bind mount](04-volumes-data.md) |
| 05 | [Container Networking: শুরু](05-networking-basics.md) |
| 06 | [Container-এর মধ্যে যোগাযোগ](06-container-communication.md) |
| 07 | [Networking গভীরে ও Troubleshooting](07-networking-deep.md) |
| 08 | [Docker Compose দিয়ে Deploy](08-compose-deploy.md) |
| 09 | [Production: Security, সীমা, Log, Monitoring](09-production-ops.md) |
| 10 | [অনেক Host: Swarm ও Kubernetes](10-swarm-kubernetes.md) |
| 11 | [VM থেকে Container: পরিকল্পনা](11-migration-planning.md) |
| 12 | [Web, App ও Database সরানো](12-migrate-web-db.md) |
| 13 | [Asterisk (VoIP) সরানো](13-migrate-asterisk.md) |
| 14 | [Cutover, Rollback ও Capstone](14-cutover-capstone.md) |

## Lab

[labs/vm2container](labs/vm2container/README.md): web + app + database + Asterisk, এক `compose.yml`-এ।

## কতটা পরীক্ষিত

Ubuntu 24.04, Docker Engine 29-এ পরীক্ষিত: lab-এর সব service, নাম দিয়ে যোগাযোগ ও internal network, volume ও backup/restore, SIP register, macvlan network তৈরি, এক node-এর Swarm stack। **পরীক্ষা হয়নি:** কথা/RTP-সহ আসল call, bridge mode-এ Asterisk NAT, একাধিক host, Kubernetes manifest, MySQL dump, আসল VM থেকে data সরানো, reboot, Podman/RHEL।
