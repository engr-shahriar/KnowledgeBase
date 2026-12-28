#!/usr/bin/env python3
"""AGI: caller-এর দেওয়া নম্বর ও PIN database-এ মেলায়। ফল VERIFIED variable-এ: YES, NO বা LOCKED।

dialplan: AGI(verify_agi.py)      database বানানো: verify_agi.py --add 1001 4321
"""
import hashlib
import hmac
import os
import sqlite3
import sys
import time

DB = os.getenv("VERIFY_DB", "/var/lib/asterisk/verify.db")


def database():
    db = sqlite3.connect(DB)
    db.execute("CREATE TABLE IF NOT EXISTS customer(id TEXT PRIMARY KEY, salt BLOB, pin BLOB,"
               " fails INT DEFAULT 0, locked_until INT DEFAULT 0)")
    return db


def digest(pin, salt):
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, 200_000)


def check(db, customer, pin):
    row = db.execute("SELECT salt, pin, fails, locked_until FROM customer WHERE id=?", (customer,)).fetchone()
    if not row:
        return "NO"
    salt, saved, fails, locked = row
    if locked > time.time():
        return "LOCKED"
    if hmac.compare_digest(digest(pin, salt), saved):
        db.execute("UPDATE customer SET fails=0 WHERE id=?", (customer,))
        return "YES"
    fails += 1                                       # ৩ বার ভুল = ১৫ মিনিট বন্ধ
    db.execute("UPDATE customer SET fails=?, locked_until=? WHERE id=?",
               (fails % 3, time.time() + 900 if fails >= 3 else 0, customer))
    return "NO"


def agi(command):
    print(command, flush=True)
    return sys.stdin.readline().strip()              # যেমন: 200 result=1234


def ask(sound, digits):
    answer = agi(f"GET DATA {sound} 8000 {digits}")
    return answer.split("result=")[1].split()[0]


def main():
    while sys.stdin.readline().strip():              # Asterisk-এর পাঠানো agi_... line
        pass
    db = database()
    customer = ask("custom/enter-id", 10)
    pin = ask("custom/enter-pin", 4)
    result = check(db, customer, pin)
    db.commit()
    agi(f'SET VARIABLE CUSTOMER "{customer}"')
    agi(f'SET VARIABLE VERIFIED "{result}"')


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--add":
        db, salt = database(), os.urandom(16)
        db.execute("INSERT OR REPLACE INTO customer(id, salt, pin) VALUES(?,?,?)",
                   (sys.argv[2], salt, digest(sys.argv[3], salt)))
        db.commit()
    else:
        main()
