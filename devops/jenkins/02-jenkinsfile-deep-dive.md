# Jenkins ২: Jenkinsfile বিস্তারিত

[⬅ পূর্ববর্তী: Install](01-why-install-first-job.md) | [Jenkins guide](README.md) | [পরবর্তী: Agent, credential ও project ➡](03-agents-credentials-project.md)

<!-- {% raw %} -->

---

## ১. কেন Jenkinsfile?

`Jenkinsfile` হলো repo-র ভেতরে রাখা pipeline-এর code।

- Pipeline-এর পরিবর্তনও **pull request**-এ review হয়
- প্রতিটি branch-এর নিজস্ব pipeline থাকতে পারে
- Jenkins server নষ্ট হলেও pipeline হারায় না

একে বলে **Pipeline as Code**। দুই ধরন আছে: **Declarative** (`pipeline { }`, গোছানো, এটাই ব্যবহার করুন) আর **Scripted** (`node { }`, পুরো Groovy, পুরনো বা জটিল ক্ষেত্রে)।

---

## ২. পূর্ণ কাঠামো এক নজরে

```groovy
pipeline {
    agent any                     // কোথায় চলবে
    environment { }               // variable
    parameters { }                // চালানোর সময় user-এর input
    options { }                   // pipeline-এর আচরণ
    triggers { }                  // কখন নিজে চালু হবে
    tools { }                     // Maven/JDK/Node-এর কোন version
    stages {
        stage('Name') {
            when { }              // শর্ত
            steps { }             // কাজ
            post { }              // stage শেষে
        }
    }
    post { }                      // পুরো pipeline শেষে
}
```

## ৩. প্রতিটি block, কেন ও কীভাবে

### `environment`: বারবার লাগা মান

```groovy
environment {
    APP_NAME  = 'shop-api'
    IMAGE     = "registry.example.com/${APP_NAME}"
    SHORT_SHA = "${env.GIT_COMMIT.take(7)}"
}
```

| অংশ | মানে |
|---|---|
| `'single quote'` | যেমন আছে তেমন লেখা |
| `"double quote"` | ভেতরের `${...}` বদলে মান বসে |
| `env.GIT_COMMIT` | Git checkout-এর পর Jenkins যে commit hash দেয় |
| `.take(7)` | প্রথম ৭ অক্ষর |

### `parameters`: হাতে চালানোর সময় বেছে নেওয়া

```groovy
parameters {
    choice(name: 'ENVIRONMENT', choices: ['dev', 'staging', 'prod'], description: 'কোথায় deploy?')
    string(name: 'VERSION', defaultValue: 'latest', description: 'কোন version')
    booleanParam(name: 'RUN_TESTS', defaultValue: true, description: 'Test চালাব?')
}
```

ব্যবহার: `params.ENVIRONMENT`। প্রথমবার build চালানোর পর **Build with Parameters** button আসে।

### `options`

```groovy
options {
    timeout(time: 30, unit: 'MINUTES')               // আটকে গেলে বন্ধ
    disableConcurrentBuilds()                        // একসাথে দুই deploy নয়
    buildDiscarder(logRotator(numToKeepStr: '20'))   // পুরনো build মুছে disk বাঁচাও
    timestamps()                                     // log-এর প্রতি লাইনে সময় (Timestamper plugin)
    retry(1)                                         // পুরো pipeline-এর চেষ্টা সংখ্যা
}
```

### `triggers`: কে চালু করবে

```groovy
triggers {
    pollSCM('H/5 * * * *')   // প্রতি ~৫ মিনিটে repo-তে নতুন commit আছে কিনা দেখো
    cron('H 2 * * *')        // প্রতিদিন রাত ২টার ঘণ্টায়
}
```

Cron-এর ৫টি ঘর: `মিনিট ঘণ্টা দিন মাস সপ্তাহের-দিন`। `H` = Jenkins নিজে একটা সময় ছড়িয়ে বেছে নেয়, যাতে সব job একই মুহূর্তে শুরু না হয়। **Polling-এর চেয়ে webhook ভালো** (পরের অংশে)।

### `when`: শর্ত

```groovy
when { branch 'main' }                                    // শুধু main (Multibranch-এ)
when { expression { params.RUN_TESTS } }                  // parameter সত্য হলে
when { changeset 'frontend/**' }                          // ওই folder বদলালে
when { allOf { branch 'main'; environment name: 'DEPLOY', value: 'yes' } }   // সব শর্ত
when { buildingTag() }                                    // git tag থেকে build হলে
```

### `steps`: সবচেয়ে কাজের step গুলো

```groovy
steps {
    checkout scm                              // এই job-এর repo আনো
    sh 'make build'                           // একটা command
    sh '''
        set -euo pipefail
        npm ci
        npm test
    '''                                       // অনেক লাইন
    script {
        def v = sh(script: 'git describe --tags --always', returnStdout: true).trim()
        currentBuild.description = "version ${v}"
    }
    dir('frontend') { sh 'npm run build' }    // ওই folder-এ ঢুকে চালাও
    retry(3) { sh './smoke-test.sh' }         // fail হলে ৩ বার পর্যন্ত
    timeout(time: 5, unit: 'MINUTES') { sh './wait-ready.sh' }
    archiveArtifacts artifacts: 'dist/**', fingerprint: true
    junit 'reports/*.xml'
    stash name: 'build', includes: 'dist/**'  // পরের stage-এর জন্য তুলে রাখো
    unstash 'build'
}
```

| Step | কেন |
|---|---|
| `set -euo pipefail` | `-e` error-এ থামো, `-u` অজানা variable-এ থামো, `pipefail` pipe-এর মাঝের error ধরো |
| `npm ci` | lock file অনুযায়ী হুবহু install (CI-এর জন্য) |
| `script { }` | Declarative-এর ভেতরে Groovy code লাগলে |
| `returnStdout: true` | output-টা variable-এ ফেরত দাও; `.trim()` শেষের newline কাটে |
| `archiveArtifacts` | build-এর ফল Jenkins-এ রাখো, download করা যায় |
| `fingerprint` | কোন file কোন build থেকে, তার চিহ্ন |
| `junit` | test report থেকে graph ও fail তালিকা |
| `stash/unstash` | stage আলাদা agent-এ চললে file পাঠানো |

### `parallel`: সময় বাঁচানো

```groovy
stage('Checks') {
    failFast true                 // একটা fail করলে বাকিগুলো থামাও
    parallel {
        stage('Lint')     { steps { sh 'npm run lint' } }
        stage('Unit')     { steps { sh 'npm test' } }
        stage('Security') { steps { sh 'trivy fs --exit-code 1 --severity CRITICAL .' } }
    }
}
```

`trivy fs .` = এই folder scan করো; `--severity CRITICAL` শুধু গুরুতর; `--exit-code 1` পেলে fail করাও।

### `input`: মানুষের অনুমোদন

```groovy
stage('Approve') {
    when { branch 'main' }
    agent none                                   // অপেক্ষার সময় agent আটকে রেখো না
    steps {
        timeout(time: 1, unit: 'HOURS') {
            input message: 'Production-এ deploy করব?', ok: 'Deploy'
        }
    }
}
```

⚠️ Stage-এর `agent none` কাজে আসে শুধু যখন pipeline-এর একদম উপরেও `agent none` থাকে এবং বাকি প্রতিটি stage-এ আলাদা agent দেওয়া হয়। উপরে `agent any` থাকলে অপেক্ষার পুরো সময় সেই agent ব্যস্ত থাকে।

### `post`: শেষে কী হবে

```groovy
post {
    always   { junit allowEmptyResults: true, testResults: 'reports/*.xml' }
    success  { echo 'সফল' }
    failure  { mail to: 'team@example.com', subject: "FAIL: ${env.JOB_NAME} #${env.BUILD_NUMBER}", body: env.BUILD_URL }
    unstable { echo 'কিছু test fail' }
    fixed    { echo 'আগে ভাঙা ছিল, এখন ঠিক' }
    cleanup  { cleanWs() }                       // সবার শেষে workspace মোছো
}
```

`cleanWs()` Workspace Cleanup plugin থেকে আসে; `mail` চলতে SMTP সেট করতে হয়।

---

## ৪. Secret আর quote: সবচেয়ে গুরুত্বপূর্ণ নিরাপত্তা নিয়ম

```groovy
withCredentials([string(credentialsId: 'api-token', variable: 'TOKEN')]) {
    sh 'curl -H "Authorization: Bearer $TOKEN" https://api.example.com'   // ✅ single quote
    // sh "curl -H 'Authorization: Bearer ${TOKEN}' ..."                  // ❌ double quote
}
```

`'single'` হলে `$TOKEN` shell নিজে পড়ে। `"double"` হলে Groovy আগে secret-টা command-এর লেখায় বসিয়ে দেয়, যা process list বা log-এ ফাঁস হতে পারে।

| `curl` অংশ | মানে |
|---|---|
| `curl` | URL-এ HTTP request পাঠাও |
| `-H "..."` | request header যোগ করো |

## ৫. ভুল ধরা

- UI-তে **Pipeline Syntax** (Snippet Generator): form পূরণ করলে সঠিক code বানিয়ে দেয়
- **Replay**: commit ছাড়া একবার বদলে চালান
- Commit-এর আগে যাচাই:

```bash
curl -X POST -u USER:API_TOKEN -F "jenkinsfile=<Jenkinsfile" \
  http://localhost:8080/pipeline-model-converter/validate
```

`-X POST` = data পাঠানোর request; `-u user:token` = login; `-F "jenkinsfile=<Jenkinsfile"` = file-এর লেখা form field হিসেবে পাঠাও।

## 🧪 Practice

1. `parameters` দিয়ে environment বেছে নেওয়া pipeline লিখুন; `prod` বেছে নিলেই শুধু `input` চাইবে।
2. তিনটি `parallel` stage বানিয়ে একটায় `sh 'exit 1'` দিন, `failFast`-এর প্রভাব দেখুন।
3. `post`-এর `failure` আর `fixed` পরীক্ষা করুন।

<!-- {% endraw %} -->

---

[⬅ পূর্ববর্তী: Install](01-why-install-first-job.md) | [Jenkins guide](README.md) | [পরবর্তী: Agent, credential ও project ➡](03-agents-credentials-project.md)
