"""Vercel serverless entrypoint — reuses the stdlib Handler from app/server.py."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
from server import Handler  # noqa: E402,F401  (Vercel serves this handler class)
