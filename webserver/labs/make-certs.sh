#!/usr/bin/env bash
# make-certs.sh: নিজের ছোট্ট CA বানিয়ে shop.lab-এর জন্য certificate দেয়। শুধু lab/office-এর ভেতরের জন্য।
# ব্যবহার: bash make-certs.sh [domain]        (default: shop.lab)
set -euo pipefail
umask 077
DOMAIN=${1:-shop.lab}
OUT=$(cd "$(dirname "$0")" && pwd)/certs
mkdir -p "$OUT"; cd "$OUT"
new_key() { openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out "$1"; }

if [ ! -f root.key ]; then      # ১. Root CA আর ২. Intermediate CA (একবারই)
  new_key root.key
  openssl req -x509 -new -key root.key -days 3650 -subj "/O=Lab/CN=Lab Root CA" -out root.crt \
    -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign"
  new_key inter.key
  openssl req -new -key inter.key -subj "/O=Lab/CN=Lab Intermediate CA" -out inter.csr
  openssl x509 -req -in inter.csr -CA root.crt -CAkey root.key -days 1825 -out chain.pem \
    -extfile <(printf 'basicConstraints=critical,CA:TRUE,pathlen:0\nkeyUsage=critical,keyCertSign,cRLSign')
fi

new_key privkey.pem             # ৩. Website-এর key, CSR, আর CA-র সই
openssl req -new -key privkey.pem -subj "/CN=$DOMAIN" -addext "subjectAltName=DNS:$DOMAIN,DNS:www.$DOMAIN" -out site.csr
openssl x509 -req -in site.csr -CA chain.pem -CAkey inter.key -days 90 -copy_extensions copy -out cert.pem \
  -extfile <(printf 'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth')
cat cert.pem chain.pem > fullchain.pem
openssl pkcs12 -export -in fullchain.pem -inkey privkey.pem -name web -passout pass:changeit -out web.p12
openssl verify -CAfile root.crt -untrusted chain.pem cert.pem
echo "তৈরি: $OUT  (fullchain.pem, privkey.pem, web.p12, root.crt)"
