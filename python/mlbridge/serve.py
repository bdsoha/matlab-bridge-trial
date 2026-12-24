"""Local service that runs ported functions for one MATLAB session."""
import argparse
import hmac
import json
import os
import secrets
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import registry
from .compare import compare
from .data_io import load_request, save_reply


def alive(pid):
    if os.name == "nt":
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x100000, False, pid)
        if not h:
            return False
        running = ctypes.windll.kernel32.WaitForSingleObject(h, 0) == 258
        ctypes.windll.kernel32.CloseHandle(h)
        return running
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def watch(pid):
    while alive(pid):
        time.sleep(2)
    os._exit(0)


def handle(base, home):
    r = load_request(base + "_in.mat")
    os.unlink(base + "_in.mat")
    if r["expected"] is None:
        out, g = registry.invoke(r["id"], r["args"], r["nargout"], r["globals"])
        save_reply(base + "_out.mat", [*out, *(g[k] for k in g.changed)], g.changed)
        return "ok"
    t = time.perf_counter()
    pairs = registry.replay(r)
    seconds = time.perf_counter() - t
    tol = registry.tolerance(r["id"])
    d = [(label, compare(e, o, tol["rtol"], tol["atol_scale"])) for label, e, o in pairs]
    with open(home / "shadow.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"id": r["id"], "ok": all(x.ok for _, x in d), "seconds": seconds,
                            "outputs": {label: x.text for label, x in d}, "ratio": max((x.ratio for _, x in d), default=0)}) + "\n")
    return "ok"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--home", type=Path, required=True)
    p.add_argument("--info", type=Path, required=True)
    p.add_argument("--parent", type=int, default=0)
    a = p.parse_args()
    a.home, a.info = a.home.resolve(), a.info.resolve()
    registry.load_ports()
    token = secrets.token_hex(16)
    one_at_a_time = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        disable_nagle_algorithm = True
        wbufsize = -1

        def do_GET(self):
            """GET, because MATLAB waits a second for permission before sending a POST body."""
            q = {k: v[0] for k, v in parse_qs(urlsplit(self.path).query).items()}
            if not hmac.compare_digest(q.get("token", "").encode(), token.encode()):
                self.send_error(403)
                return
            if "stop" in q:
                os._exit(0)
            try:
                if "ping" in q:
                    text = "ok"
                else:
                    with one_at_a_time:
                        text = handle(q["call"], a.home)
            except registry.MatlabError as e:
                text = f"raise\n{e.identifier}\n{e.message}"
            except Exception:
                text = "error\n" + traceback.format_exc()
            text = text.rstrip("\n") + "\n"
            data = text.encode()
            self.send_response_only(200)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Lines", str(text.count("\n")))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    tmp = a.info.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.write(fd, f"http://127.0.0.1:{server.server_port}/\n{token}\n{os.getpid()}\n".encode())
    os.close(fd)
    os.replace(tmp, a.info)
    if a.parent:
        threading.Thread(target=watch, args=(a.parent,), daemon=True).start()
    server.serve_forever()


if __name__ == "__main__":
    main()
