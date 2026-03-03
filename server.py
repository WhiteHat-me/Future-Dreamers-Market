#!/usr/bin/env python3
"""
FD Market - Local Dev Server
Reads SUPABASE_URL and SUPABASE_ANON_KEY from .env and injects
them into js/config.js at request time. All other files are served as-is.

Usage:
  python3 server.py          # serves on http://localhost:8080
  python3 server.py 3000     # custom port
"""

import os
import sys
import mimetypes
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

# ── Load .env ──────────────────────────────────────────────────────────────────
def load_env(path=".env"):
    env = {}
    try:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, val = line.partition("=")
                env[key.strip()] = val.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    return env

env_vars = load_env()

SUPABASE_URL     = os.environ.get("SUPABASE_URL",     env_vars.get("SUPABASE_URL",     ""))
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", env_vars.get("SUPABASE_ANON_KEY", ""))

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    print("⚠️  WARNING: SUPABASE_URL or SUPABASE_ANON_KEY not set.")
    print("   Create a .env file next to server.py with:")
    print("   SUPABASE_URL=https://xxxx.supabase.co")
    print("   SUPABASE_ANON_KEY=your-anon-key")
    print()

BASE_DIR = Path(__file__).parent


# ── Request Handler ────────────────────────────────────────────────────────────
class FDMarketHandler(BaseHTTPRequestHandler):

    def log_message(self, fmt, *args):
        print(f"  {self.command} {self.path}")

    def do_GET(self):
        # Normalize path
        url_path = self.path.split("?")[0]
        if url_path == "/":
            url_path = "/index.html"

        file_path = BASE_DIR / url_path.lstrip("/")

        # Directory → try index.html
        if file_path.is_dir():
            file_path = file_path / "index.html"

        if not file_path.exists() or not file_path.is_file():
            self.send_error(404, f"File not found: {url_path}")
            return

        mime, _ = mimetypes.guess_type(str(file_path))
        mime = mime or "application/octet-stream"

        content = file_path.read_bytes()

        # Inject env vars into config.js
        if file_path.name == "config.js":
            text = content.decode("utf-8")
            text = text.replace("%%SUPABASE_URL%%",      SUPABASE_URL)
            text = text.replace("%%SUPABASE_ANON_KEY%%", SUPABASE_ANON_KEY)
            content = text.encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", len(content))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(content)


# ── Main ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    server = HTTPServer(("0.0.0.0", port), FDMarketHandler)
    print(f"🚀 FD Market running at http://localhost:{port}")
    print(f"   SUPABASE_URL      = {SUPABASE_URL or '(not set)'}")
    print(f"   SUPABASE_ANON_KEY = {'*' * min(len(SUPABASE_ANON_KEY), 20) + '...' if SUPABASE_ANON_KEY else '(not set)'}")
    print(f"\n   Press Ctrl+C to stop.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Server stopped.")
