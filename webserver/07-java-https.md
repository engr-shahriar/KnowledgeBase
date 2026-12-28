# Module 07: Java-তে HTTPS: Tomcat, Spring Boot

[⬅ পূর্ববর্তী: Apache-তে HTTPS](06-apache-https.md) | [Course home](README.md) | [পরবর্তী: নবায়ন ও Troubleshooting ➡](08-renew-troubleshoot.md)

**Level:** Intermediate → Expert · **সময়:** ৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 7.1 আগে পথ বাছুন ⭐

![Java app-এ HTTPS: দুই পথ](images/java-options.svg)

বেশির ভাগের জন্য **পথ ১**: Java-তে কিছু প্রায় ধরতেই হয় না, নবায়নে app restart লাগে না।

## 7.2 পথ ১: সামনে Nginx/Apache

[Module 05](05-nginx-https.md) বা [06](06-apache-https.md)-এর config-এ `/app/` অংশটাই এই কাজ করে। কিন্তু Java-কে বলতে হবে "visitor আসলে HTTPS-এ এসেছে"। Lab-এ একটা JSP দিয়ে দেখা ফল:

```
বলার আগে:   scheme=http  secure=false     ← app ভুল http:// link বানাবে, অসীম redirect হতে পারে
বলার পরে:   scheme=https secure=true      ✅
```

**Tomcat:** `server.xml`-এর `<Engine ...>`-এর ভেতরে:

```xml
<Valve className="org.apache.catalina.valves.RemoteIpValve"
       remoteIpHeader="X-Forwarded-For" protocolHeader="X-Forwarded-Proto" />
```

**Spring Boot:** `application.properties`-এ:

```properties
server.address=127.0.0.1
server.port=8080
server.forward-headers-strategy=native
```

⚠️ App-কে শুধু `127.0.0.1`-এ শোনান (Tomcat: `<Connector port="8080" address="127.0.0.1" ...>`), নইলে লোকে 8080 দিয়ে তালা এড়িয়ে সরাসরি ঢুকবে।

## 7.3 Java-র দুই সিন্দুক

| | Keystore | Truststore |
|---|---|---|
| ভেতরে | **আমার** key + certificate | **যাদের আমি বিশ্বাস করি** (CA) |
| কখন লাগে | আমি server | আমি client: অন্য HTTPS site/API-তে যাই |
| কোথায় | `web.p12` (আপনি বানান) | JDK-র `cacerts` |
| উপমা | নিজের পাসপোর্ট | চেনা দেশের তালিকা |

## 7.4 পথ ২ক: Tomcat নিজে

### Install

```bash
sudo apt install -y tomcat11          # Ubuntu 26.04। 24.04-এ tomcat10, নিচের path-এও 10
curl -I http://localhost:8080
```

| 🟠 Package-এ কী কোথায় | |
|---|---|
| Config | `/etc/tomcat11/server.xml` |
| App (`.war`) রাখুন | `/var/lib/tomcat11/webapps/` |
| Log | `/var/log/tomcat11/`, `journalctl -u tomcat11` |
| User | `tomcat` |

🔴 RHEL-এ, বা tomcat.apache.org থেকে নামালে path আলাদা (`$CATALINA_BASE/conf/server.xml`), ভেতরের লেখা একই।

### Certificate বসানো

Tomcat **নিজের user-এ** file পড়ে, root হিসেবে নয়:

```bash
sudo mkdir -p /etc/tomcat11/ssl
sudo cp certs/{cert,chain,privkey}.pem certs/web.p12 /etc/tomcat11/ssl/
sudo chown -R root:tomcat /etc/tomcat11/ssl
sudo chmod 750 /etc/tomcat11/ssl && sudo chmod 640 /etc/tomcat11/ssl/*
```

### `server.xml`: PEM দিয়ে ⭐ (সহজ)

`<Service name="Catalina">`-এর ভেতরে, 8080-এর Connector-এর নিচে ([`connector-pem.xml`](labs/tomcat/connector-pem.xml)):

```xml
<Connector port="8443" protocol="org.apache.coyote.http11.Http11NioProtocol"
           maxThreads="150" SSLEnabled="true" scheme="https" secure="true">
    <UpgradeProtocol className="org.apache.coyote.http2.Http2Protocol" />
    <SSLHostConfig protocols="TLSv1.2+TLSv1.3">
        <Certificate certificateFile="/etc/tomcat11/ssl/cert.pem"
                     certificateKeyFile="/etc/tomcat11/ssl/privkey.pem"
                     certificateChainFile="/etc/tomcat11/ssl/chain.pem" type="EC" />
    </SSLHostConfig>
</Connector>
```

### অথবা PKCS12 দিয়ে ([`connector-p12.xml`](labs/tomcat/connector-p12.xml))

```xml
<Connector port="8443" protocol="org.apache.coyote.http11.Http11NioProtocol"
           maxThreads="150" SSLEnabled="true" scheme="https" secure="true">
    <UpgradeProtocol className="org.apache.coyote.http2.Http2Protocol" />
    <SSLHostConfig protocols="TLSv1.2+TLSv1.3">
        <Certificate certificateKeystoreFile="/etc/tomcat11/ssl/web.p12"
                     certificateKeystoreType="PKCS12"
                     certificateKeystorePassword="changeit" type="EC" />
    </SSLHostConfig>
</Connector>
```

| অংশ | মানে |
|---|---|
| `SSLEnabled="true"` | এই দরজায় তালা |
| `scheme`, `secure` | App-কে বলে "এটা HTTPS" |
| `UpgradeProtocol` | HTTP/2 |
| `type="EC"` | Key-এর ধরন। RSA key হলে `type="RSA"`। একই site-এ RSA ও EC দুটো certificate দিলে এটা দিয়ে আলাদা করা হয় |

```bash
sudo systemctl restart tomcat11
curl --cacert certs/root.crt https://shop.lab:8443/
sudo journalctl -u tomcat11 -n 50 | grep -iE 'severe|exception'      # চালু না হলে
```

`changeit` শুধু lab-এর password। আসল কাজে লম্বা password দিন, আর `server.xml` যেন অন্য কেউ পড়তে না পারে।

### শুধু HTTPS-এ বাধ্য করা

App-এর `WEB-INF/web.xml`-এ (আর 8080-র Connector-এ `redirectPort="8443"` থাকতে হবে):

```xml
<security-constraint>
    <web-resource-collection>
        <web-resource-name>all</web-resource-name>
        <url-pattern>/*</url-pattern>
    </web-resource-collection>
    <user-data-constraint>
        <transport-guarantee>CONFIDENTIAL</transport-guarantee>
    </user-data-constraint>
</security-constraint>
```

**8443 ছাড়া সরাসরি 443?** Ubuntu-র package-এ অনুমতি (`CAP_NET_BIND_SERVICE`) আগে থেকেই আছে, `port="443"` লিখলেই হয়। Tomcat-কে root হিসেবে **চালাবেন না**।

## 7.5 পথ ২খ: Spring Boot নিজে

আলাদা server লাগে না, Tomcat app-এর ভেতরেই। `application.properties`, **SSL bundle** দিয়ে (Spring Boot 3.2+) ⭐:

```properties
server.port=8443
server.ssl.bundle=web
spring.ssl.bundle.pem.web.reload-on-update=true
spring.ssl.bundle.pem.web.keystore.certificate=file:/etc/myapp/ssl/fullchain.pem
spring.ssl.bundle.pem.web.keystore.private-key=file:/etc/myapp/ssl/privkey.pem
```

`reload-on-update=true` = file বদলালে restart ছাড়াই নতুন certificate।

পুরনো version, বা PKCS12 থাকলে:

```properties
server.port=8443
server.ssl.key-store=file:/etc/myapp/ssl/web.p12
server.ssl.key-store-type=PKCS12
server.ssl.key-store-password=${KEYSTORE_PASSWORD}
server.ssl.key-alias=web
```

⚠️ Key বা password কখনো `src/main/resources`-এ রেখে Git-এ তুলবেন না। Environment variable নিন।

**অন্য Java server:** Jetty, WildFly, Quarkus-ও একই `web.p12` নেয়; শুধু setting-এর নাম আলাদা।

## 7.6 `keytool`: Java-র নিজের হাতিয়ার

```bash
# ভেতরে কী আছে দেখা
keytool -list -v -keystore web.p12
# "PrivateKeyEntry" ✅ = key আছে     "trustedCertEntry" ❌ = শুধু certificate, server চালানো যাবে না
```

সবকিছু keytool দিয়ে করতে চাইলে (কেনা certificate-এর জন্য):

```bash
# ১. Key বানাও
keytool -genkeypair -alias web -keyalg EC -groupname secp256r1 -dname "CN=shop.com" \
  -ext "SAN=dns:shop.com,dns:www.shop.com" -storetype PKCS12 -keystore shop.p12
# ২. CSR বানাও, CA-কে দাও
keytool -certreq -alias web -keystore shop.p12 -ext "SAN=dns:shop.com,dns:www.shop.com" -file shop.csr
# ৩. CA-র উত্তর (cert + intermediate + root এক file-এ) একই alias-এ ঢোকাও ⭐
keytool -importcert -alias web -keystore shop.p12 -file reply-chain.pem
```

⚠️ ধাপ ৩-এ **একই alias** (`web`)। অন্য alias দিলে key আর certificate জোড়া লাগে না, এটাই keytool-এর এক নম্বর ভুল।

## 7.7 `PKIX path building failed`: Java যখন client ⭐

Java app অন্য HTTPS server-এ (office-এর API, নিজের CA) যেতে গিয়ে বলে:

```
PKIX path building failed: ... unable to find valid certification path to requested target
```

মানে: ওই server-এর CA আমার চেনা তালিকায় নেই।

1. **আগে দেখুন server chain পাঠাচ্ছে কিনা** ([Module 08](08-renew-troubleshoot.md))। না পাঠালে দোষ server-এর, Java-র নয়।
2. নিজের CA হলে root যোগ করুন:

```bash
sudo keytool -importcert -alias lab-root -file root.crt -cacerts       # password default: changeit
```

JDK upgrade-এ `cacerts` নতুন হয়ে যেতে পারে। স্থায়ী চাইলে আলাদা truststore: `-Djavax.net.ssl.trustStore=/etc/myapp/trust.p12`। (আলাদা truststore দিলে public CA-গুলো আর থাকে না; দুটোই লাগলে `cacerts` copy করে তাতে যোগ করুন।) 🟠 Ubuntu-র package-এর Java `update-ca-certificates` থেকেও CA পায়।

⛔ Internet-এর "trust all certificates" code কখনো production-এ নয়: তালা আছে, কিন্তু যে কেউ খুলতে পারে।

---

## ✅ Checkpoint

- [ ] পথ ১ আর ২-এর কোনটা আমার
- [ ] `scheme=http` সমস্যা ও সমাধান
- [ ] Keystore আর truststore-এর পার্থক্য
- [ ] `PrivateKeyEntry` কেন জরুরি

## 🧪 Practice

1. Tomcat-এ PEM দিয়ে, তারপর PKCS12 দিয়ে HTTPS চালান।
2. `webapps/app/index.jsp`-এ `<%=request.getScheme()%>` লিখে Nginx-এর পেছনে `RemoteIpValve` সহ ও ছাড়া তুলনা করুন।
3. `web.p12`-এর ভুল password দিয়ে restart করুন, log-এ `keystore password was incorrect` খুঁজুন, ঠিক করুন।

---

[⬅ পূর্ববর্তী: Apache-তে HTTPS](06-apache-https.md) | [Course home](README.md) | [পরবর্তী: নবায়ন ও Troubleshooting ➡](08-renew-troubleshoot.md)
