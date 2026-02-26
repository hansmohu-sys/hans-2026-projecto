#!/usr/bin/env python3
import http.server
import socketserver
import json
import os
import urllib.parse
import time
from datetime import datetime

PORT = 8000
DATA_FILE = 'producers.json'

class Handler(http.server.SimpleHTTPRequestHandler):
    def _read_json(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def _write_json(self, arr):
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(arr, f, ensure_ascii=False, indent=2)

    def do_POST(self):
        if self.path == '/api/producer':
            length = int(self.headers.get('Content-Length', 0))
            raw = self.rfile.read(length).decode('utf-8') if length else ''
            ctype = self.headers.get('Content-Type', '')
            data = {}
            try:
                if 'application/json' in ctype:
                    data = json.loads(raw or '{}')
                else:
                    parsed = urllib.parse.parse_qs(raw)
                    data = {k: v[0] for k, v in parsed.items()}
            except Exception:
                data = {}

            name = data.get('name')
            if not name:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.end_headers()
                self.wfile.write(json.dumps({'ok': False, 'error': 'name required'}).encode('utf-8'))
                return

            arr = self._read_json()
            item = {
                'id': int(time.time() * 1000),
                'name': name,
                'category': data.get('category', 'otro'),
                'desc': data.get('desc', ''),
                'createdAt': datetime.utcnow().isoformat() + 'Z'
            }
            arr.append(item)
            try:
                self._write_json(arr)
                self.send_response(200)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.end_headers()
                self.wfile.write(json.dumps({'ok': True, 'item': item}).encode('utf-8'))
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json; charset=utf-8')
                self.end_headers()
                self.wfile.write(json.dumps({'ok': False, 'error': 'write_failed'}).encode('utf-8'))
            return
        # fallback to default
        return http.server.SimpleHTTPRequestHandler.do_POST(self)

    def do_GET(self):
        if self.path == '/api/producers':
            arr = self._read_json()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(json.dumps({'ok': True, 'items': arr}).encode('utf-8'))
            return
        return http.server.SimpleHTTPRequestHandler.do_GET(self)

if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)) or '.')
    with socketserver.TCPServer(('0.0.0.0', PORT), Handler) as httpd:
        print(f"Serving at http://localhost:{PORT}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print('\nShutting down')
            httpd.server_close()
