# Module 10: অনেক Host: Swarm ও Kubernetes

[⬅ পূর্ববর্তী](09-production-ops.md) | [Course home](README.md) | [পরবর্তী ➡](11-migration-planning.md)

**Level:** Expert · **সময়:** ২ ঘণ্টা

Compose এক host-এর জন্য। Host মরলেও service চালু রাখতে **orchestrator** লাগে।

## ১. Swarm (সহজ)

```bash
docker swarm init --advertise-addr <manager-IP>
docker swarm join-token worker        # অন্য host-এ যে command চালাবেন তা দেখায়
```

`stack.yml`:

```yaml
services:
  web:
    image: nginx:1.28-alpine
    ports: ["8088:80"]
    deploy:
      replicas: 2
      update_config: {order: start-first}
```

```bash
docker stack deploy -c stack.yml demo
docker stack services demo
docker service scale demo_web=3
docker service update --image nginx:1.29-alpine demo_web
docker service rollback demo_web
docker stack rm demo
```

`replicas` = কয়টা copy; `start-first` = নতুনটা চালু করে পরে পুরনোটা থামাও; `-c` = compose file। Stack `build:` করে না, image আগে registry-তে রাখুন।

**Host-দের মধ্যে network:** `overlay`। দরকারি port: `2377/tcp` (management), `7946/tcp+udp` (node যোগাযোগ), `4789/udp` (overlay data)। এগুলো শুধু node-দের জন্য খুলুন। Publish করা port যেকোনো node-এ এলে **routing mesh** ঠিক জায়গায় পাঠায়।

⚠️ Database-এর local volume অন্য node-এ যায় না। DB-কে placement constraint দিয়ে এক node-এ রাখুন, অথবা shared storage ([Ceph course](../ceph/README.md)) বা DB-র নিজস্ব replication।

## ২. Kubernetes

| Compose | Kubernetes |
|---|---|
| service | Deployment + Service |
| network নাম | Service DNS |
| ports | Service / Ingress / Gateway |
| volume | PersistentVolumeClaim |
| secrets | Secret |
| healthcheck | liveness / readiness probe |
| network internal | NetworkPolicy |

```yaml
apiVersion: apps/v1
kind: Deployment
metadata: {name: app}
spec:
  replicas: 3
  selector: {matchLabels: {app: app}}
  template:
    metadata: {labels: {app: app}}
    spec:
      containers:
        - name: app
          image: ghcr.io/USER/shop-app:1.0
          ports: [{containerPort: 8000}]
          readinessProbe:
            httpGet: {path: /health, port: 8000}
---
apiVersion: v1
kind: Service
metadata: {name: app}
spec:
  selector: {app: app}
  ports: [{port: 8000, targetPort: 8000}]
```

এটা শুধু রূপরেখা; lab-এর app চালাতে `env` ও Secret-ও লাগবে। পুরো শেখা: [Module 16](../devops/16-kubernetes-basics.md), [17](../devops/17-kubernetes-advanced.md), [18](../devops/18-helm-kustomize.md)।

## ৩. কোনটা?

| অবস্থা | পরামর্শ |
|---|---|
| ১টা server | Compose |
| ২–৫টা, সরল দরকার | Swarm |
| বড় দল, অনেক service, cloud | Kubernetes (ছোট শুরুতে k3s) |

Compose ভালোভাবে না চালিয়ে Kubernetes-এ যাবেন না।

---

[⬅ পূর্ববর্তী](09-production-ops.md) | [Course home](README.md) | [পরবর্তী ➡](11-migration-planning.md)
