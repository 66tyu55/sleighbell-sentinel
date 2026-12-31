#!/usr/bin/env python3
"""Tiny web face for Sleighbell Sentinel (Sprite HTTPS URL demo)."""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

from agent import briefing, render_text

HERE = os.path.dirname(__file__)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        with open(os.path.join(HERE, "inventory.sample.json")) as fh:
            report = briefing(json.load(fh))
        if self.path == "/api/briefing":
            body = json.dumps(report, indent=2).encode()
            ctype = "application/json"
        else:
            body = ("<!doctype html><title>Sleighbell Sentinel</title>"
                    "<h1>🔔 Sleighbell Sentinel</h1>"
                    "<p>A personal deadline &amp; allowance watchdog, "
                    "living on a Fly.io Sprite. It watches expiring "
                    "credits, trials and bounty deadlines and ranks "
                    "what to eat today. Briefings are computed "
                    "deterministically on the Sprite; an OpenRouter "
                    "connector summary layer is wired for the Sprites "
                    "gateway, so no API key ever touches this Sprite."
                    "</p><pre>"
                    + render_text(report) + "</pre>").encode()
            ctype = "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print(f"Sleighbell Sentinel on :{port}")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
