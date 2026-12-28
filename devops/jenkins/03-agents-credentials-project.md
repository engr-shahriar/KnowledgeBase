# Jenkins ৩: Agent, credential, webhook ও একটি পূর্ণ project

[⬅ পূর্ববর্তী: Jenkinsfile](02-jenkinsfile-deep-dive.md) | [Jenkins guide](README.md) | [পরবর্তী: Admin ও troubleshooting ➡](04-admin-security-troubleshooting.md)

<!-- {% raw %} -->

---

## ১. Agent: কেন controller-এ build করবেন না

- Build-এর code controller-এ চললে সে Jenkins-এর secret পড়তে পারে
- ভারী build controller-কে ধীর বা বন্ধ করে দেয়
- আলাদা ভাষা/OS-এর জন্য আলাদা machine দরকার

তাই: **Manage Jenkins → Nodes → Built-In Node → Number of executors = 0** (agent যোগ করার পর)।

## ২. SSH agent যোগ করা

### Agent server-এ

```bash
sudo apt update && sudo apt install -y openjdk-21-jre git
sudo useradd -m -d /home/jenkins -s /bin/bash jenkins
sudo mkdir -p /home/jenkins/.ssh
```

| অংশ | মানে |
|---|---|
| `&&` | আগেরটা সফল হলে তবেই পরেরটা |
| `useradd` | নতুন user |
| `-m` | home folder বানাও |
| `-d /home/jenkins` | home কোথায় |
| `-s /bin/bash` | login shell |
| `mkdir -p` | folder বানাও; আগে থাকলে বা parent না থাকলেও সমস্যা নেই |

### Controller-এ key বানানো

```bash
ssh-keygen -t ed25519 -f ./jenkins_agent -C "jenkins-agent" -N ""
```

| অংশ | মানে |
|---|---|
| `-t ed25519` | আধুনিক ও ছোট key type |
| `-f ./jenkins_agent` | file-এর নাম; `jenkins_agent` (private) ও `jenkins_agent.pub` (public) হবে |
| `-C` | চেনার জন্য মন্তব্য |
| `-N ""` | passphrase ছাড়া (automation-এর জন্য; key সাবধানে রাখুন) |

Public key agent-এর `/home/jenkins/.ssh/authorized_keys`-এ বসান, তারপর:

```bash
sudo chown -R jenkins:jenkins /home/jenkins/.ssh
sudo chmod 700 /home/jenkins/.ssh
sudo chmod 600 /home/jenkins/.ssh/authorized_keys
```

`chown -R user:group` = ভেতরের সব সহ মালিক বদলাও; `700` = শুধু মালিক পড়া/লেখা/ঢোকা; `600` = শুধু মালিক পড়া/লেখা। Permission ঢিলা থাকলে SSH key মানে না।

### Jenkins UI-তে

1. **Manage Jenkins → Credentials → Add** → *SSH Username with private key*, ID `agent-key`, username `jenkins`, private key paste
2. **Manage Jenkins → Nodes → New Node** → নাম `linux-1`, *Permanent Agent*
3. Remote root directory `/home/jenkins`, label `linux docker`, Launch method *via SSH*, host, credential `agent-key`
4. Host key verification: known_hosts দিয়ে যাচাই রাখুন

Pipeline-এ: `agent { label 'linux && docker' }` (দুই label-ই আছে এমন agent)।

## ৩. Docker agent: প্রতিবার পরিষ্কার পরিবেশ

```groovy
pipeline {
    agent {
        docker {
            image 'node:22-alpine'
            label 'docker'
            args  '-v npm-cache:/root/.npm'
        }
    }
    stages {
        stage('Test') { steps { sh 'node -v && npm ci && npm test' } }
    }
}
```

`image` = এই container-এর ভেতরে build চলবে; `args` = `docker run`-এ বাড়তি option (এখানে npm cache রাখা)। *Docker Pipeline* plugin ও agent-এ Docker লাগে। Agent-এর `jenkins` user-কে `sudo usermod -aG docker jenkins` (`-a` যোগ করো, `-G` group) দিলে Docker চালাতে পারবে। ⚠️ `docker` group কার্যত root ক্ষমতা।

## ৪. Credential: password code-এ নয়

| ধরন | ব্যবহার |
|---|---|
| Username with password | registry, Git |
| Secret text | API token |
| SSH Username with private key | server-এ ঢোকা |
| Secret file | kubeconfig, `.env` |

```groovy
withCredentials([
    usernamePassword(credentialsId: 'registry', usernameVariable: 'REG_USER', passwordVariable: 'REG_PASS'),
    file(credentialsId: 'kubeconfig', variable: 'KUBECONFIG')
]) {
    sh '''
        echo "$REG_PASS" | docker login registry.example.com -u "$REG_USER" --password-stdin
        kubectl get pods
    '''
}
```

`--password-stdin` = password command line-এ না লিখে pipe থেকে পড়ো। Block শেষ হলে variable ও temp file উধাও, log-এ মান `****`।

## ৫. Multibranch Pipeline ও webhook

**কেন Multibranch:** প্রতিটি branch ও PR-এর জন্য নিজে job বানায়, branch মুছলে job-ও যায়।

1. **New Item → Multibranch Pipeline**
2. Branch Sources → GitHub → credential + repo URL
3. Script Path `Jenkinsfile` → Save

**Webhook** (GitHub নিজে Jenkins-কে খবর দেয়): Repo → Settings → Webhooks → Add:
- Payload URL `https://jenkins.example.com/github-webhook/` (শেষের `/` জরুরি)
- Content type `application/json`, একটি Secret দিন
- Events: push ও pull request

Jenkins internet থেকে পৌঁছানো না গেলে polling ব্যবহার করুন।

---

## ৬. পূর্ণ project: test → image → scan → push → deploy

```groovy
pipeline {
    agent { label 'docker' }

    options {
        timeout(time: 30, unit: 'MINUTES')
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    environment {
        REGISTRY = 'registry.example.com'
        IMAGE    = "${REGISTRY}/shop/api"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                script { env.TAG = env.GIT_COMMIT.take(7) }
            }
        }
        stage('Test') {
            steps {
                sh '''
                    mkdir -p reports
                    docker build --target test -t "$IMAGE:test-$TAG" .
                    docker run --rm -v "$PWD/reports:/app/reports" "$IMAGE:test-$TAG" \
                        pytest -q --junitxml=/app/reports/unit.xml
                '''
            }
            post { always { junit allowEmptyResults: true, testResults: 'reports/*.xml' } }
        }
        stage('Build image') {
            steps { sh 'docker build -t "$IMAGE:$TAG" .' }
        }
        stage('Scan') {
            steps { sh 'trivy image --exit-code 1 --severity CRITICAL "$IMAGE:$TAG"' }
        }
        stage('Push') {
            when { branch 'main' }
            steps {
                withCredentials([usernamePassword(credentialsId: 'registry',
                        usernameVariable: 'U', passwordVariable: 'P')]) {
                    sh '''
                        echo "$P" | docker login "$REGISTRY" -u "$U" --password-stdin
                        docker push "$IMAGE:$TAG"
                        docker logout "$REGISTRY"
                    '''
                }
            }
        }
        stage('Deploy') {
            when { branch 'main' }
            steps {
                input message: "Deploy ${env.TAG}?"
                sshagent(['deploy-key']) {
                    sh '''
                        ssh deploy@app.example.com \
                          "cd /opt/shop && TAG=$TAG docker compose pull && TAG=$TAG docker compose up -d"
                    '''
                }
            }
        }
    }

    post {
        always { sh 'docker image rm "$IMAGE:test-$TAG" || true' }
    }
}
```

| অংশ | মানে |
|---|---|
| `--target test` | Dockerfile-এর `test` নামের stage পর্যন্ত build |
| `-t name:tag` | image-এর নাম ও tag |
| `.` | build context = বর্তমান folder |
| `run --rm` | কাজ শেষে container মুছে যাবে |
| `-v "$PWD/reports:/app/reports"` | report container-এর বাইরে পাওয়ার জন্য folder জোড়া |
| `sshagent` | *SSH Agent* plugin: key সাময়িকভাবে load |
| `ssh user@host "cmd"` | দূরের server-এ command চালাও (host key আগে `known_hosts`-এ থাকতে হবে) |
| `docker compose pull` / `up -d` | নতুন image নামাও / background-এ চালু করো |
| `\|\| true` | fail করলেও build fail কোরো না |

## ৭. Shared Library: একই code অনেক repo-তে

```
jenkins-library/
├── vars/
│   └── dockerBuild.groovy
└── src/            (ঐচ্ছিক class)
```

```groovy
// vars/dockerBuild.groovy
def call(Map cfg) {
    sh "docker build -t ${cfg.image}:${cfg.tag} ."
}
```

**Manage Jenkins → System → Global Trusted Pipeline Libraries**-এ repo যোগ করুন (নাম `company`), তারপর:

```groovy
@Library('company') _
pipeline {
    agent { label 'docker' }
    stages { stage('Build') { steps { dockerBuild(image: 'shop/api', tag: env.BUILD_NUMBER) } } }
}
```

`vars/`-এর file-এর নামই step-এর নাম হয়ে যায়।

## 🧪 Practice

1. একটা SSH agent যোগ করে controller-এর executor 0 করুন।
2. উপরের project-টা নিজের ছোট app-এ চালান (deploy বাদে শুরু করুন)।
3. Webhook বা polling দিয়ে push-এ নিজে build হওয়া দেখুন।

<!-- {% endraw %} -->

---

[⬅ পূর্ববর্তী: Jenkinsfile](02-jenkinsfile-deep-dive.md) | [Jenkins guide](README.md) | [পরবর্তী: Admin ও troubleshooting ➡](04-admin-security-troubleshooting.md)
