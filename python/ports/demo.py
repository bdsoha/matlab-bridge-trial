"""Small functions for testing the bridge itself."""
import os
import socket
import threading
import time

import numpy as np
import scipy.io as sio

from mlbridge.registry import export


@export("demo/echo")
def _(*values):
    return values


@export("demo/fail")
def _(message):
    raise RuntimeError(message)


@export("demo/odd")
def _():
    return object()


@export("demo/noisy")
def _(x):
    print("text from Python", flush=True)
    return x


@export("demo/exit")
def _():
    os._exit(3)


@export("demo/sleep")
def _(seconds):
    time.sleep(seconds.item())
    return seconds


@export("demo/total")
def _(x):
    return float(x.sum())


def serve_bytes(server):
    while True:
        c, _ = server.accept()
        c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        with c, c.makefile("rb") as f:
            for line in f:
                word, n = line.split()
                if word == b"put":
                    c.sendall(f"{float(np.frombuffer(f.read(int(n))).sum())!r}\n".encode())
                else:
                    c.sendall(np.arange(int(n) // 8, dtype=float).tobytes())


@export("demo/byte_server")
def _():
    """Take and give raw bytes on a local port, to time a connection that uses no files."""
    server = socket.create_server(("127.0.0.1", 0))
    threading.Thread(target=serve_bytes, args=(server,), daemon=True).start()
    return float(server.getsockname()[1])


def best(f):
    seconds = []
    for _ in range(2):
        t = time.perf_counter()
        f()
        seconds.append(time.perf_counter() - t)
    return min(seconds)


@export("demo/copy_probe")
def _(mat, raw, shape):
    """Seconds for each way Python can read and write one large array of doubles."""
    shape = tuple(int(n) for n in shape.ravel())
    count = int(np.prod(shape))

    def read():
        return np.fromfile(raw, "f8", count).reshape(shape, order="F")

    def mapped():
        return np.memmap(raw, "f8", "r", shape=shape, order="F")

    def map_write():
        m = np.memmap(raw + ".out", "f8", "w+", shape=shape, order="F")
        m[...] = a
        m.flush()
        del m

    def write(sized):
        with open(raw + ".out", "wb", buffering=0) as f:
            if sized:
                f.truncate(a.nbytes)
            f.write(memoryview(a.T))

    a = read()
    t = {
        "loadmat": best(lambda: sio.loadmat(mat)["z"]),
        "fromfile": best(read),
        "map": best(mapped),
        "map_and_sum": best(lambda: mapped().sum()),
        "sum": best(a.sum),
        "tofile": best(lambda: a.T.tofile(raw + ".out")),
        "write": best(lambda: write(False)),
        "write_sized": best(lambda: write(True)),
        "map_write": best(map_write),
        "savemat": best(lambda: sio.savemat(mat + ".out", {"z": a}, format="5")),
    }
    os.unlink(raw + ".out")
    os.unlink(mat + ".out")
    return t
