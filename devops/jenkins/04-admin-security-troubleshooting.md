# Jenkins ৪: Admin, security, backup ও troubleshooting

[⬅ পূর্ববর্তী: Agent ও project](03-agents-credentials-project.md) | [Jenkins guide](README.md)

<!-- {% raw %} -->

---

## ১. প্রতিদিনের command

```bash
sudo systemctl restart jenkins             # service আবার চালু
sudo journalctl -u jenkins -f              # জীবন্ত log
sudo journalctl -u jenkins --since "1 hour ago"
sudo ss -tlnp | grep 8080                  # 8080-এ কে শুনছে
df -h /var/lib/jenkins                     # disk কত ভরা
du -sh /var/lib/jenkins/jobs/* | sort -h   # কোন job বেশি জায়গা নিচ্ছে
```

| অংশ | মানে |
|---|---|
| `journalctl -u jenkins` | শুধু jenkins unit-এর log |
| `-f` | নতুন লাইন আসতে থাকবে (follow) |
| `ss -tlnp` | TCP, listening, port number, কোন process |
| `\| grep 8080` | শুধু 8080 থাকা লাইন |
| `df -h` / `du -sh` | disk / folder-এর আকার, মানুষের পড়ার মতো |
| `sort -h` | আকার অনুযায়ী সাজাও |

Service-এর port বা Java option বদলাতে:

```bash
sudo systemctl edit jenkins
```

```ini
[Service]
Environment="JENKINS_PORT=9090"
Environment="JAVA_OPTS=-Djava.awt.headless=true -Xmx2g"
```

তারপর `sudo systemctl restart jenkins`। `-Xmx2g` = Java সর্বোচ্চ ২ GB memory নেবে।

## ২. Jenkins home: কোথায় কী

| Path | কী |
|---|---|
| `config.xml` | মূল config |
| `jobs/` | job ও build-এর ইতিহাস |
| `plugins/` | plugin |
| `secrets/`, `credentials.xml` | secret (একসাথে থাকলেই decrypt হয়) |
| `workspace/` | সাময়িক; backup লাগে না |

## ৩. Backup ও restore

```bash
sudo systemctl stop jenkins
sudo tar -czf /backup/jenkins-$(date +%F).tar.gz \
  --exclude=workspace --exclude=caches -C /var/lib jenkins
sudo systemctl start jenkins
```

| অংশ | মানে |
|---|---|
| `tar -c` | নতুন archive বানাও |
| `-z` | gzip compress |
| `-f file` | এই নামে |
| `$(date +%F)` | আজকের তারিখ (`2026-12-28`) |
| `--exclude` | এগুলো বাদ |
| `-C /var/lib jenkins` | আগে `/var/lib`-এ যাও, তারপর `jenkins` folder নাও |

Restore:

```bash
sudo systemctl stop jenkins
sudo tar -xzf /backup/jenkins-2026-12-28.tar.gz -C /var/lib    # -x = খোলো
sudo chown -R jenkins:jenkins /var/lib/jenkins
sudo systemctl start jenkins
```

⚠️ Backup-এ secret থাকে; encrypt করে আলাদা জায়গায় রাখুন, আর মাঝে মাঝে restore পরীক্ষা করুন।

## ৪. Upgrade

1. [LTS changelog ও upgrade guide](https://www.jenkins.io/changelog-stable/) পড়ুন (Java version-এর শর্তও)
2. Backup নিন, সম্ভব হলে test instance-এ আগে চালান
3. `sudo apt update && sudo apt install --only-upgrade jenkins` (`--only-upgrade` = থাকলে তবেই upgrade)
4. Plugin update করুন, কয়েকটা job চালিয়ে যাচাই

## ৫. Plugin ও Configuration as Code

Plugin যত কম, তত ভালো। Docker image-এ plugin আগে থেকে বসাতে:

```dockerfile
FROM jenkins/jenkins:lts-jdk21
COPY plugins.txt /usr/share/jenkins/ref/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/ref/plugins.txt
```

`plugins.txt`:

```
workflow-aggregator
git
docker-workflow
credentials-binding
ssh-agent
configuration-as-code
```

**JCasC** (`jenkins.yaml`) দিয়ে UI-র setting code-এ:

```yaml
jenkins:
  systemMessage: "Managed by code. UI-তে বদলাবেন না।"
  numExecutors: 0
  securityRealm:
    local:
      allowsSignup: false
      users:
        - id: admin
          password: ${ADMIN_PASSWORD}
  authorizationStrategy:
    loggedInUsersCanDoAnything:
      allowAnonymousRead: false
```

```bash
docker build -t my-jenkins .
docker run -d -p 8080:8080 \
  -e CASC_JENKINS_CONFIG=/var/jenkins_config/jenkins.yaml \
  -e ADMIN_PASSWORD='change-me' \
  -e JAVA_OPTS=-Djenkins.install.runSetupWizard=false \
  -v "$PWD/jenkins.yaml:/var/jenkins_config/jenkins.yaml:ro" \
  -v jenkins_home:/var/jenkins_home my-jenkins
```

`-e` = environment variable; `runSetupWizard=false` = প্রথমবারের wizard বাদ; `:ro` = read-only। বাস্তবে password secret store থেকে দিন।

## ৬. Security checklist

- [ ] HTTPS reverse proxy-র পেছনে, VPN/IP সীমাবদ্ধতা সহ
- [ ] Anonymous access বন্ধ; SSO/LDAP ও role অনুযায়ী অনুমতি
- [ ] Controller-এ executor 0
- [ ] Credential folder অনুযায়ী ভাগ; `"${SECRET}"` interpolation নয়
- [ ] বাইরের fork-এর PR-কে secret দেবেন না
- [ ] Core ও plugin নিয়মিত update; security advisory অনুসরণ
- [ ] In-process Script Approval-এ না বুঝে approve নয়

## ৭. Troubleshooting

| লক্ষণ | কারণ | সমাধান |
|---|---|---|
| Service start হয় না | Java নেই/পুরনো, port ব্যস্ত | `journalctl -u jenkins`, `java -version`, `ss -tlnp` |
| Build "waiting for next available executor" | agent offline, label মেলে না | Nodes পাতা ও label দেখুন |
| `docker: permission denied` | user `docker` group-এ নেই | `usermod -aG docker jenkins`, তারপর agent reconnect |
| `command not found` | agent-এর PATH-এ tool নেই | tool install, বা Docker agent |
| `No space left on device` | পুরনো build/image | `buildDiscarder`, `cleanWs()`, `docker system prune -f` |
| `Host key verification failed` | known_hosts-এ নেই | `ssh-keyscan` দিয়ে যোগ, fingerprint মিলিয়ে |
| Webhook-এ build হয় না | URL/firewall | GitHub-এর *Recent Deliveries* দেখুন |

```bash
ssh-keyscan app.example.com >> ~/.ssh/known_hosts   # server-এর public key যোগ (>> = শেষে জোড়ো)
docker system prune -f                              # বন্ধ container ও অব্যবহৃত image/network মোছো (-f = জিজ্ঞেস না করে)
```

## ৮. Interview প্রশ্ন

1. Declarative vs Scripted pipeline? 2. Controller-এ build কেন নয়? 3. Secret কীভাবে সামলান? 4. `stash` vs `archiveArtifacts`? (stash একই build-এর stage-এর মধ্যে; artifact build শেষেও থাকে) 5. Jenkins backup-এ কী রাখবেন?

## 🧪 Practice

1. Backup নিন, একটা job মুছুন, restore করে ফিরিয়ে আনুন।
2. JCasC দিয়ে wizard ছাড়া Jenkins চালান।

<!-- {% endraw %} -->

---

[⬅ পূর্ববর্তী: Agent ও project](03-agents-credentials-project.md) | [Jenkins guide](README.md)
