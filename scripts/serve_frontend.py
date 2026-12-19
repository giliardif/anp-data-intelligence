"""Serve the portable HTML demo locally; production API serves /app/ itself."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import os

if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1] / 'frontend'
    port = int(os.environ.get('PORT', '3000'))
    server = ThreadingHTTPServer(('0.0.0.0', port), partial(SimpleHTTPRequestHandler, directory=str(root)))
    print(f'ANP demo: http://localhost:{port}', flush=True)
    server.serve_forever()
