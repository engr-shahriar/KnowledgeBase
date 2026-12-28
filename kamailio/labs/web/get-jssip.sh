#!/bin/sh
# JsSIP নামিয়ে এক file-এ বানায়, তারপর page চালু করে। Node.js 18+ লাগবে।
cd "$(dirname "$0")" || exit 1
t=$(mktemp -d); (cd "$t" && npm i --silent jssip@3.15.1 esbuild && echo "window.JsSIP = require('jssip');" > e.js && npx esbuild e.js --bundle --minify --outfile=jssip.js) && cp "$t/jssip.js" . && rm -rf "$t"
echo "খুলুন: https://172.30.0.5:8443 (একবার certificate মেনে নিন), তারপর http://127.0.0.1:8099"
exec python3 -m http.server 8099 --bind 127.0.0.1
