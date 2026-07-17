"""Human-readable console logging, so you can watch requests arrive live.

Deliberately plain `print` rather than the `logging` module: this is meant to be
read by a person watching a terminal during development, not shipped to a log
aggregator. Everything flushes immediately so lines appear in real time rather
than sitting in a buffer.
"""

import os
import sys
from datetime import datetime

# Honour NO_COLOR (https://no-color.org) and skip colour when piped to a file.
_USE_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")


class C:
    DIM = "\033[2m" if _USE_COLOR else ""
    RESET = "\033[0m" if _USE_COLOR else ""
    BLUE = "\033[34m" if _USE_COLOR else ""
    GREEN = "\033[32m" if _USE_COLOR else ""
    YELLOW = "\033[33m" if _USE_COLOR else ""
    RED = "\033[31m" if _USE_COLOR else ""
    CYAN = "\033[36m" if _USE_COLOR else ""


METHOD_COLOR = {
    "GET": C.BLUE,
    "POST": C.GREEN,
    "PATCH": C.YELLOW,
    "DELETE": C.RED,
}


def _stamp() -> str:
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]


def _fmt(value: object) -> str:
    text = repr(value) if isinstance(value, str) else str(value)
    return text if len(text) <= 60 else text[:57] + "…'"


def log_call(fn: str, **fields: object) -> None:
    """Print one line describing a handler doing its work."""
    detail = " ".join(f"{C.DIM}{k}={C.RESET}{_fmt(v)}" for k, v in fields.items())
    print(f"{C.DIM}{_stamp()}{C.RESET}    {C.CYAN}{fn}{C.RESET}  {detail}", flush=True)


def log_request(method: str, path: str) -> None:
    color = METHOD_COLOR.get(method, "")
    print(
        f"{C.DIM}{_stamp()}{C.RESET}  {color}→ {method:<6}{C.RESET} {path}",
        flush=True,
    )


def log_response(method: str, path: str, status: int, ms: float) -> None:
    color = C.GREEN if status < 400 else C.RED
    print(
        f"{C.DIM}{_stamp()}{C.RESET}  {color}← {status}{C.RESET}    "
        f"{method} {path} {C.DIM}({ms:.1f}ms){C.RESET}",
        flush=True,
    )


def log_result(summary: str) -> None:
    print(f"{C.DIM}{_stamp()}      ↳ {summary}{C.RESET}", flush=True)
