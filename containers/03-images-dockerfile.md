# Module 03: Image ও Dockerfile

[⬅ পূর্ববর্তী](02-install-first-container.md) | [Course home](README.md) | [পরবর্তী ➡](04-volumes-data.md)

<!-- {% raw %} -->

**Level:** Beginner → Intermediate · **সময়:** ২ ঘণ্টা

Lab-এর app-এর [Dockerfile](labs/vm2container/app/Dockerfile):

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
RUN useradd --system --uid 10001 appuser
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["python", "app.py"]
```

| লাইন | মানে |
|---|---|
| `FROM` | কোন ভিত image থেকে শুরু |
| `WORKDIR` | ভেতরের কাজের folder |
| `COPY` | host থেকে image-এ file |
| `RUN` | **build করার সময়** command |
| `useradd` / `USER` | root নয়, সাধারণ user হিসেবে চলবে |
| `EXPOSE` | documentation মাত্র; port **খোলে না** (খোলে `-p`) |
| `HEALTHCHECK` | app সত্যিই সাড়া দিচ্ছে কিনা |
| `CMD` | **container চালু হলে** command; `["..."]` form-এ stop signal সরাসরি পৌঁছায় |

## Build ও চালানো

```bash
docker build -t shop-app:1.0 ./app
docker run -d --name app1 -p 8000:8000 shop-app:1.0
docker inspect -f '{{.State.Health.Status}}' app1
```

`-t নাম:version` = tag; শেষের `./app` = **build context** (যে folder-এর file COPY করা যায়)।

## Layer cache

প্রতিটি instruction এক স্তর। কম বদলায় এমন জিনিস আগে (dependency), বেশি বদলায় এমন পরে (code)। `.dockerignore`-এ `.git`, `secrets/`, `backup/` রাখুন।

## Multi-stage

Compile-এর tool চূড়ান্ত image-এ রাখার দরকার নেই:

```dockerfile
FROM golang:1.25 AS build
WORKDIR /src
COPY . .
RUN CGO_ENABLED=0 go build -o /app

FROM gcr.io/distroless/static-debian12
COPY --from=build /app /app
CMD ["/app"]
```

`AS build` = স্তরের নাম; `--from=build` = ঐ স্তর থেকে শুধু ফল আনো।

## নিয়ম

- ⚠️ password, key image-এ `COPY`/`ENV` করবেন না; layer থেকে বের করা যায়
- এক container, এক প্রধান process
- Registry-তে রাখা: `docker login`, `docker tag shop-app:1.0 ghcr.io/USER/shop-app:1.0`, `docker push ...`
- Internet ছাড়া server-এ: `docker save -o app.tar shop-app:1.0` তারপর `docker load -i app.tar`

## 🧪 Practice

`app.py`-র লেখা বদলে `shop-app:1.1` বানান, `docker history` দিয়ে কোন স্তর নতুন দেখুন। আরও: [DevOps Module 10](../devops/10-docker-advanced-compose.md)।

<!-- {% endraw %} -->

---

[⬅ পূর্ববর্তী](02-install-first-container.md) | [Course home](README.md) | [পরবর্তী ➡](04-volumes-data.md)
