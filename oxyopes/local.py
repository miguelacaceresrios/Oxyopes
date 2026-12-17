"""Levanta un proyecto local solo mientras se captura.

Dos modos:
  dir = "..."            sirve una carpeta estática en un puerto libre
  run = "..." + port     ejecuta el comando (npm run dev, go run ...) y espera a que responda
"""
from __future__ import annotations

import functools
import os
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Iterator

from .config import Project


class LocalError(RuntimeError):
    pass


def _responds(url: str) -> bool:
    try:
        urllib.request.urlopen(url, timeout=2)
        return True
    except urllib.error.HTTPError:
        return True  # respondió, aunque sea con 404/401
    except (urllib.error.URLError, OSError, TimeoutError):
        return False


class _Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


@contextmanager
def _static(folder: Path) -> Iterator[str]:
    if not (folder / "index.html").exists():
        raise LocalError(f"{folder} no tiene index.html")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(folder)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{srv.server_address[1]}"
    finally:
        srv.shutdown()
        srv.server_close()


def _kill_tree(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    if sys.platform == "win32":
        # npm y go run dejan hijos vivos: hay que tumbar el árbol completo
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()


@contextmanager
def _command(cmd: str, cwd: Path, port: int, timeout: int, log: Path) -> Iterator[str]:
    base = f"http://127.0.0.1:{port}"
    if _responds(base):
        # Ya está corriendo (por ejemplo lo tienes abierto): se usa tal cual y no se toca
        yield base
        return

    log.parent.mkdir(parents=True, exist_ok=True)
    out = open(log, "w", encoding="utf-8", errors="replace")
    kw = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if sys.platform == "win32" \
        else {"start_new_session": True}
    proc = subprocess.Popen(cmd, shell=True, cwd=cwd, stdout=out, stderr=subprocess.STDOUT,
                            stdin=subprocess.DEVNULL, **kw)
    try:
        t0 = time.monotonic()
        while not _responds(base):
            if proc.poll() is not None:
                raise LocalError(f"'{cmd}' terminó con código {proc.returncode} — ver {log}")
            if time.monotonic() - t0 > timeout:
                raise LocalError(f"'{cmd}' no respondió en {port} tras {timeout}s — ver {log}")
            time.sleep(0.5)
        yield base
    finally:
        _kill_tree(proc)
        out.close()


@contextmanager
def running(project: Project, logs: Path) -> Iterator[str]:
    """Devuelve la URL base del proyecto, levantándolo si hace falta."""
    if project.dir:
        with _static(project.dir) as base:
            yield base
    elif project.run:
        with _command(project.run, project.cwd, project.port, project.ready_timeout,
                      logs / f"{project.name}.log") as base:
            yield base
    else:
        yield project.base
