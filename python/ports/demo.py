"""Small functions for testing the bridge itself."""
import os
import time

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
