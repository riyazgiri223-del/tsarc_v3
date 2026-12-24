"""Start a local web server for tsarc and open it in the browser.

Usage:
  python serve.py            # serve on the first free port from 5173 up, then open the browser
  python serve.py --no-open  # serve without opening the browser
  python serve.py 8000       # serve on a specific port
"""
import http.server
import os
import socket
import socketserver
import sys
import threading
import webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
START_PORT = 5173


def free_port(start):
    port = start
    while port < start + 50:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(('127.0.0.1', port))
                return port
            except OSError:
                port += 1
    raise SystemExit('No free port found near %d' % start)


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, fmt, *args):
        pass


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    open_browser = '--no-open' not in sys.argv[1:]
    if args:
        port = int(args[0])
    else:
        port = free_port(START_PORT)
    url = 'http://localhost:%d/' % port
    server = Server(('127.0.0.1', port), Handler)
    print('tsarc is running at %s' % url)
    print('Press Ctrl+C to stop.')
    if open_browser:
        threading.Timer(0.7, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nStopped.')


if __name__ == '__main__':
    main()
