#!/bin/sh
# keepalived-এর জন্য: ২ সেকেন্ডের মধ্যে উত্তর না এলে "অসুস্থ"
timeout 2 /usr/bin/fs_cli -x status 2>/dev/null | grep -q 'is ready'
