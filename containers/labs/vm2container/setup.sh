#!/usr/bin/env bash
# প্রথমবার: secret বানায়, তারপর সব চালু করে
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p secrets
chmod 700 secrets
if [ ! -s secrets/db_password.txt ]; then
  openssl rand -hex 24 > secrets/db_password.txt
fi
# container-এর ভেতরের non-root user যেন পড়তে পারে; বাইরের folder 700
chmod 644 secrets/db_password.txt
docker compose up -d --build --wait
docker compose ps
