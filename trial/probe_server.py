import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer


def make(version, buffered):
    class H(BaseHTTPRequestHandler):
        protocol_version = version
        wbufsize = -1 if buffered else 0

        def reply(self):
            t = time.perf_counter()
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            wait = (time.perf_counter() - t) * 1000
            text = f"{self.request_version} {self.command} body {len(body)} arrived after {wait:.0f} ms | " + "; ".join(
                f"{k}={v}" for k, v in self.headers.items())
            self.send_response(200)
            self.send_header("Content-Length", str(len(text)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(text.encode())

        do_GET = do_POST = reply

        def log_message(self, *a):
            pass
    return H


servers = [HTTPServer(("127.0.0.1", 0), make(*a)) for a in (("HTTP/1.0", True), ("HTTP/1.0", False), ("HTTP/1.1", False))]
for s in servers:
    threading.Thread(target=s.serve_forever, daemon=True).start()
with open(sys.argv[1], "w") as f:
    f.write("\n".join(str(s.server_port) for s in servers))
time.sleep(240)
