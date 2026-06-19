#!/usr/bin/env python3
"""
Simple HTTP server for Ocean Across frontend
No dependencies needed - uses Python's built-in http.server
"""

import http.server
import socketserver
import os
from urllib.parse import urlparse
from pathlib import Path
import sys

PORT = 3000
FRONTEND_DIR = Path(__file__).parent

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(FRONTEND_DIR), **kwargs)
    
    def do_GET(self):
        # Route all requests to index.html for SPA
        if self.path != '/' and not os.path.exists(FRONTEND_DIR / self.path.lstrip('/')):
            self.path = '/index.html'
        return super().do_GET()
    
    def end_headers(self):
        # Cache busting - don't cache HTML
        if self.path.endswith('.html'):
            self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
            self.send_header('Pragma', 'no-cache')
            self.send_header('Expires', '0')
        super().end_headers()

if __name__ == '__main__':
    os.chdir(FRONTEND_DIR)
    
    try:
        with socketserver.TCPServer(('', PORT), MyHTTPRequestHandler) as httpd:
            print(f"""
╔════════════════════════════════════════════════════╗
║      🌊 Ocean Across Frontend Server               ║
╚════════════════════════════════════════════════════╝

✅ Server running on: http://localhost:{PORT}
📂 Serving from: {FRONTEND_DIR}

Press Ctrl+C to stop the server
        """)
            httpd.serve_forever()
    except OSError as e:
        print(f"❌ Error: {e}")
        print(f"\n💡 Port {PORT} is already in use.")
        print(f"Try killing the previous server or using a different port:")
        print(f"   python server.py {PORT + 1}")
        sys.exit(1)
    except KeyboardInterrupt:
        print('\n\n✋ Server stopped.')
