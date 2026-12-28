# Jenkins ১: কেন Jenkins, install আর প্রথম job

[Jenkins guide](README.md) | [পরবর্তী: Jenkinsfile বিস্তারিত ➡](02-jenkinsfile-deep-dive.md)

<!-- {% raw %} -->

---

## ১. কেন Jenkins? (সমস্যা থেকে শুরু)

ধরুন আপনার team-এ ৫ জন developer। প্রতিবার release দিতে একজনকে হাতে করতে হয়:

```
git pull → build → test → file server-এ copy → service restart → দেখা সব ঠিক আছে কিনা
```

সমস্যা:

| হাতে করলে | ফল |
|---|---|
| কেউ test চালাতে ভুলে যায় | ভাঙা code production-এ যায় |
| ধাপের ক্রম একেকজন একেকভাবে করে | "আমার বেলায় তো কাজ করল!" |
| যিনি জানেন তিনি ছুটিতে | release আটকে যায় |
| কে কখন কী deploy করল লেখা নেই | সমস্যা খুঁজতে ঘণ্টা পার |

**Jenkins** হলো একটা automation server। আপনি ধাপগুলো একবার লিখে দেন, তারপর প্রতিবার code push হলে Jenkins নিজে একই ক্রমে, একইভাবে সেগুলো চালায় আর প্রতিটি run-এর log রেখে দেয়।

**উপমা:** Jenkins হলো একজন অক্লান্ত সহকারী, যাকে একটা checklist দিয়েছেন। সে রাত ৩টায়ও ধাপ বাদ দেয় না।

### কখন Jenkins, কখন নয়

| পরিস্থিতি | পছন্দ |
|---|---|
| নিজের data center, internet-বিচ্ছিন্ন network, bank/telecom | **Jenkins** |
| অনেক পুরনো বা অদ্ভুত system-এর সাথে জোড়া লাগাতে হবে | **Jenkins** (হাজারো plugin) |
| Code GitHub-এ, ছোট team, server সামলানোর লোক নেই | GitHub Actions |
| সবকিছু GitLab-এ | GitLab CI |

দাম: Jenkins বিনামূল্যে, কিন্তু server, update, backup, security **আপনাকেই** সামলাতে হবে।

---

## ২. মূল শব্দগুলো

| শব্দ | মানে | উপমা |
|---|---|---|
| **Controller** | মূল Jenkins server: UI, schedule, config | ম্যানেজার |
| **Agent (node)** | যে machine-এ আসল কাজ চলে | কর্মী |
| **Executor** | একটা agent একসাথে কয়টা build চালাতে পারে | কর্মীর হাত |
| **Job / Project** | একটা কাজের সংজ্ঞা | checklist |
| **Build** | job-এর একবার চালানো, নম্বরসহ (#1, #2) | checklist-এর একদিনের কপি |
| **Workspace** | agent-এ সেই job-এর কাজের folder | কাজের টেবিল |
| **Pipeline** | code হিসেবে লেখা job | লিখিত রেসিপি |
| **Plugin** | বাড়তি ক্ষমতা | phone-এর app |
| **Artifact** | build থেকে রাখার মতো ফল (jar, zip, report) | তৈরি পণ্য |

---

## ৩. Install: পদ্ধতি ক (Ubuntu/Debian server)

### ধাপ ১: Java (Jenkins নিজে Java-তে লেখা)

```bash
sudo apt update
sudo apt install -y fontconfig openjdk-21-jre
java -version
```

| অংশ | কী করে |
|---|---|
| `sudo` | admin ক্ষমতায় চালাও |
| `apt update` | package-এর তালিকা নতুন করো (install করে না) |
| `apt install` | package বসাও |
| `-y` | সব প্রশ্নে আগেই "yes" |
| `fontconfig` | UI-এর graph/chart আঁকতে font লাগে |
| `openjdk-21-jre` | Java 21 runtime (JRE = চালানোর জন্য, JDK = build করার জন্য) |
| `java -version` | ঠিক version বসেছে কিনা যাচাই |

### ধাপ ২: Jenkins-এর signing key ও repository

```bash
sudo wget -O /etc/apt/keyrings/jenkins-keyring.asc \
  https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key
```

| অংশ | কী করে |
|---|---|
| `wget` | internet থেকে file নামাও |
| `-O <path>` | নামানো file এই নামে/জায়গায় রাখো (বড় হাতের O) |
| `\` | command পরের লাইনে চলছে |
| key file | Jenkins-এর "সই যাচাইয়ের" key: package আসল কিনা apt এটা দিয়ে বোঝে |

```bash
echo "deb [signed-by=/etc/apt/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/" \
  | sudo tee /etc/apt/sources.list.d/jenkins.list > /dev/null
```

| অংশ | কী করে |
|---|---|
| `echo "..."` | লেখাটা output-এ দাও |
| `deb` | এটা Debian package-এর source |
| `[signed-by=...]` | এই repo-র package এই key দিয়েই যাচাই করো |
| `debian-stable` | **LTS** (দীর্ঘমেয়াদি stable) শাখা; production-এ এটাই |
| `\|` (pipe) | আগের output পরের command-এ পাঠাও |
| `sudo tee <file>` | root হয়ে file-এ লেখো (`sudo echo > file` কাজ করে না, কারণ `>` চালায় সাধারণ user) |
| `> /dev/null` | screen-এ আবার ছাপিও না |

### ধাপ ৩: Install ও চালু

```bash
sudo apt update
sudo apt install -y jenkins
sudo systemctl enable --now jenkins
sudo systemctl status jenkins
```

| অংশ | কী করে |
|---|---|
| দ্বিতীয় `apt update` | নতুন repo থেকে তালিকা আনো |
| `systemctl enable` | reboot হলেও নিজে চালু হবে |
| `--now` | এখনই start করো |
| `status` | চলছে কিনা (`active (running)` খুঁজুন; `q` দিয়ে বের হন) |

RHEL/Rocky-তে:

```bash
sudo wget -O /etc/yum.repos.d/jenkins.repo https://pkg.jenkins.io/rpm-stable/jenkins.repo
sudo dnf install -y fontconfig java-21-openjdk jenkins
sudo systemctl daemon-reload          # নতুন service file systemd-কে পড়াও
sudo systemctl enable --now jenkins
```

## ৪. Install: পদ্ধতি খ (Docker দিয়ে, শেখার জন্য সবচেয়ে সহজ)

```bash
docker run -d --name jenkins \
  -p 8080:8080 -p 50000:50000 \
  -v jenkins_home:/var/jenkins_home \
  --restart unless-stopped \
  jenkins/jenkins:lts-jdk21
```

| অংশ | কী করে |
|---|---|
| `docker run` | image থেকে নতুন container চালাও |
| `-d` | background-এ |
| `--name jenkins` | container-এর নাম |
| `-p 8080:8080` | host:container port; web UI |
| `-p 50000:50000` | agent যে port দিয়ে controller-এ যুক্ত হয় |
| `-v jenkins_home:/var/jenkins_home` | সব data (job, plugin, user) volume-এ; container মুছলেও থাকবে |
| `--restart unless-stopped` | crash/reboot-এ আবার চালু |
| `jenkins/jenkins:lts-jdk21` | official image, LTS, Java 21 |

## ৫. প্রথমবার খোলা (unlock)

```bash
# server install
sudo cat /var/lib/jenkins/secrets/initialAdminPassword
# Docker install
docker exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

`cat` = file-এর লেখা দেখাও; `docker exec jenkins <cmd>` = চলমান `jenkins` container-এর ভেতরে command চালাও।

তারপর: `http://<server-ip>:8080` → password paste → **Install suggested plugins** → নিজের admin user বানান → Jenkins URL confirm করুন।

⚠️ 8080 port internet-এ খোলা রাখবেন না। সামনে HTTPS সহ reverse proxy দিন ([Module 08](../08-nginx-web-servers.md))।

---

## ৬. প্রথম job: Freestyle (UI দিয়ে)

1. **New Item** → নাম `hello-job` → **Freestyle project** → OK
2. **Build Steps** → **Execute shell**:

```bash
echo "Build number: $BUILD_NUMBER"
echo "Workspace: $WORKSPACE"
date
whoami
```

3. **Save** → **Build Now** → বাম পাশে `#1` → **Console Output**

| অংশ | মানে |
|---|---|
| `$BUILD_NUMBER` | Jenkins নিজে দেয়: কত নম্বর run |
| `$WORKSPACE` | এই job কোন folder-এ কাজ করছে |
| `whoami` | কোন user হিসেবে চলছে (`jenkins`) |
| `Finished: SUCCESS` | সব command exit code 0 দিয়েছে |

**Freestyle-এর সীমা:** config থাকে UI-তে: version history নেই, review নেই, server গেলে হারায়। তাই বাস্তবে **Pipeline** ব্যবহার করুন।

## ৭. প্রথম Pipeline

**New Item** → `hello-pipeline` → **Pipeline** → Pipeline script-এ:

```groovy
pipeline {
    agent any
    stages {
        stage('Hello') {
            steps {
                echo 'আমার প্রথম pipeline'
                sh 'uname -a'
            }
        }
    }
}
```

| লাইন | মানে |
|---|---|
| `pipeline { }` | পুরো সংজ্ঞা এর ভেতরে |
| `agent any` | যেকোনো খালি agent-এ চালাও |
| `stages` / `stage('Hello')` | কাজের বড় ধাপ; UI-তে আলাদা ঘর হয় |
| `steps` | ধাপের ভেতরের আসল কাজ |
| `echo` | Jenkins-এর নিজের step: log-এ লেখে |
| `sh '...'` | Linux shell command (`uname -a` = OS-এর তথ্য); Windows agent-এ `bat` |

---

## 🧪 Practice

1. Docker দিয়ে Jenkins চালিয়ে unlock করুন।
2. Freestyle job-এ `exit 1` যোগ করে build করুন। কী হলো, কেন? (non-zero exit = FAILURE)
3. Pipeline-এ `Build` আর `Test` নামে আরও দুটো stage যোগ করুন।
4. `docker rm -f jenkins` দিয়ে মুছে একই command-এ আবার চালান। job গুলো আছে কি? কেন?

<!-- {% endraw %} -->

---

[Jenkins guide](README.md) | [পরবর্তী: Jenkinsfile বিস্তারিত ➡](02-jenkinsfile-deep-dive.md)
