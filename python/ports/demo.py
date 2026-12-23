"""Small functions for testing the bridge itself."""
from mlbridge.registry import export


@export("demo/echo")
def _(*values):
    return values
