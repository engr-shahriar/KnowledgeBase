#!/usr/bin/env python3
"""নকল service: দেওয়া port গুলোতে শোনে (IPv4 ও IPv6), আর একটা লাইন বলে connection বন্ধ করে।
ব্যবহার: python3 fake_services.py 22 80 443"""
import os
import socket
import socketserver
import sys
import threading


class Hello(socketserver.BaseRequestHandler):
    def handle(self):
        port = self.server.server_address[1]
        visitor = self.client_address[0].removeprefix("::ffff:")
        body = f"hello {visitor}, this is port {port}\n"
        try:
            if port in (80, 8080):
                self.request.settimeout(2)
                self.request.recv(1024)
                body = f"HTTP/1.0 200 OK\r\nContent-Length: {len(body)}\r\n\r\n{body}"
            self.request.sendall(body.encode())
        except OSError:
            pass  # scanner হঠাৎ connection কাটলে কিছু করার নেই


# kernel-এ IPv6 না থাকলে শুধু IPv4
FAMILY = socket.AF_INET6 if socket.has_ipv6 and os.path.exists("/proc/sys/net/ipv6") else socket.AF_INET


class Server(socketserver.ThreadingTCPServer):
    address_family = FAMILY
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128


for p in map(int, sys.argv[1:]):
    threading.Thread(target=Server(("", p), Hello).serve_forever).start()
