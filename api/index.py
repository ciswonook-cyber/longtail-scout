"""Vercel serverless entrypoint — reuses the stdlib Handler from app/server.py."""
import os
import sys
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
from server import Handler as _Handler


class handler(_Handler, BaseHTTPRequestHandler):
    pass
