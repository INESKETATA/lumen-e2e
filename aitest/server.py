"""Démarrage / arrêt du système sous test (NovaShop) dans un sous-processus."""
from __future__ import annotations

import contextlib
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from . import ROOT


def _free_port(preferred: int) -> int:
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextlib.contextmanager
def running_sut(cfg: dict, version: int = 1, bug: bool = False, route_log: Path | None = None,
                latency: bool = True):
    """Lance NovaShop (version / bug injecté) et renvoie son URL de base."""
    port = _free_port(cfg["sut"]["port"])
    lat = cfg["sut"].get("latency_ms", [150, 900]) if latency else [0, 0]
    env = os.environ | {
        "APP_VERSION": str(version), "INJECT_BUG": "1" if bug else "0", "PORT": str(port),
        "SUT_LATENCY_MIN_MS": str(lat[0]), "SUT_LATENCY_MAX_MS": str(lat[1]),
    }
    if route_log:
        route_log.parent.mkdir(parents=True, exist_ok=True)
        env["ROUTE_LOG"] = str(route_log)
    proc = subprocess.Popen([sys.executable, str(ROOT / "sut" / "app.py")], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://{cfg['sut']['host']}:{port}"
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(base + "/__test__/health", timeout=1)
                break
            except OSError:
                if proc.poll() is not None:
                    raise RuntimeError("Le serveur NovaShop s'est arrêté au démarrage.")
                time.sleep(0.1)
        else:
            raise RuntimeError("NovaShop n'a pas démarré à temps.")
        yield base
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
