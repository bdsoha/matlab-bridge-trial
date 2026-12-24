import socket

import numpy as np
import scipy.io as sio

import ports.demo  # noqa: F401
from mlbridge import registry


def test_copy_probe_times_every_way(tmp_path):
    z = np.asfortranarray(np.random.default_rng(1).standard_normal((1024, 128)))
    mat, raw = str(tmp_path / "copy.mat"), str(tmp_path / "copy.bin")
    sio.savemat(mat, {"z": z}, format="5")
    z.T.tofile(raw)
    out, _ = registry.invoke("demo/copy_probe", [mat, raw, np.array([[1024.0, 128.0]])], 1)
    seconds = {name: float(np.ravel(value)[0]) for name, value in out[0].items()}
    assert len(seconds) == 10 and all(0 <= s < 5 for s in seconds.values())
    assert sorted(p.name for p in tmp_path.iterdir()) == ["copy.bin", "copy.mat"]


def test_byte_server_takes_and_gives():
    out, _ = registry.invoke("demo/byte_server", [], 1)
    z = np.arange(1000.0)
    with socket.create_connection(("127.0.0.1", int(out[0].item()))) as c, c.makefile("rb") as f:
        c.sendall(b"put 8000\n" + z.tobytes())
        assert float(f.readline()) == z.sum()
        c.sendall(b"get 8000\n")
        assert np.array_equal(np.frombuffer(f.read(8000)), z)
