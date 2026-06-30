#!/usr/bin/env python3
"""
CRM Server - שומר את הלקוחות ל-CSV בכל שינוי
הרצה: python3 server.py
"""

import csv
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

csv.field_size_limit(10 * 1024 * 1024)  # 10MB per field

CSV_FILE = os.path.join(os.path.dirname(__file__), "customers.csv")
PORT = 8081

FIELDS = ["id", "name", "phone", "address", "source",
          "status", "workDate", "workDays", "includeFriday", "history", "files"]


def read_csv():
    if not os.path.exists(CSV_FILE):
        return []
    customers = []
    with open(CSV_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row["history"]       = json.loads(row.get("history") or "[]")
            row["files"]         = json.loads(row.get("files")   or "[]")
            row["includeFriday"] = row.get("includeFriday") == "1"
            customers.append(row)
    return customers


def write_csv(customers):
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        for c in customers:
            row = dict(c)
            row["history"]       = json.dumps(c.get("history", []), ensure_ascii=False)
            row["files"]         = json.dumps(c.get("files",   []), ensure_ascii=False)
            row["includeFriday"] = "1" if c.get("includeFriday") else "0"
            writer.writerow(row)
    print(f"  נשמרו {len(customers)} לקוחות → {CSV_FILE}")


class Handler(BaseHTTPRequestHandler):

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        if self.path != "/api/customers":
            self.send_response(404); self.end_headers(); return
        data = json.dumps(read_csv(), ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", len(data))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != "/api/customers":
            self.send_response(404); self.end_headers(); return
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        customers = json.loads(body.decode("utf-8"))
        write_csv(customers)
        resp = json.dumps({"status": "saved", "count": len(customers)}).encode()
        self.send_response(200)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(resp))
        self.end_headers()
        self.wfile.write(resp)

    def log_message(self, fmt, *args):
        method = args[0].split()[0] if args else ""
        if method in ("POST",):
            print(f"  [{method}] {args[0]}")


if __name__ == "__main__":
    print(f"CRM Server פועל על http://localhost:{PORT}")
    print(f"קובץ CSV: {CSV_FILE}")
    print("עצור עם Ctrl+C\n")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
