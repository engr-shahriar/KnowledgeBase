#!/usr/bin/env bash
# JsSIP-কে একটা browser file (jssip.js) বানায়। Node.js 20+ লাগে।
set -e
cd "$(dirname "$0")"
npm install --no-save jssip@3 esbuild
npx esbuild jssip --bundle --format=iife --global-name=JsSIP --outfile=jssip.js
