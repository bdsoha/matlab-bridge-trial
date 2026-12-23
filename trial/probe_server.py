import socketserver
import sys
import threading
import time


class Lines(socketserver.StreamRequestHandler):
    disable_nagle_algorithm = True

    def handle(self):
        for line in self.rfile:
            self.wfile.write(b"ok " + line)


s = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Lines)
threading.Thread(target=s.serve_forever, daemon=True).start()
with open(sys.argv[1], "w") as f:
    f.write(str(s.server_address[1]))
time.sleep(100)
