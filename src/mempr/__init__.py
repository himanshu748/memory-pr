"""Pull requests for agent memory."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("mempr")
except PackageNotFoundError:
    __version__ = "0+unknown"
