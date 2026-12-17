"""Levanta un proyecto local solo mientras se captura.

Dos modos:
  dir = "..."            sirve una carpeta estática en un puerto libre
  run = "..." + port     ejecuta el comando (npm run dev, go run ...) y espera a que responda
"""
from __future__ import annotations

import functools
import os
import socket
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


# El registro de Windows suele mapear .js/.mjs a text/plain y los navegadores
# rechazan módulos así: se fijan los tipos que importan para un sitio estático.
_TYPES = {".js": "text/javascript", ".mjs": "text/javascript", ".cjs": "text/javascript",
          ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml",
          ".wasm": "application/wasm", ".webp": "image/webp", ".avif": "image/avif",
          ".woff": "font/woff", ".woff2": "font/woff2", ".ttf": "font/ttf", ".otf": "font/otf",
          ".map": "application/json", ".webmanifest": "application/manifest+json"}

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)  # sin consolas emergentes en Windows


class _Quiet(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, **_TYPES}

    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


_net: tuple[float, bool] | None = None


def online() -> bool:
    """¿Hay internet? Se pregunta una vez por minuto, con un tope de 1,5 s."""
    global _net
    if _net and time.monotonic() - _net[0] < 60:
        return _net[1]
    ok = False
    for host in ("1.1.1.1", "8.8.8.8"):
        try:
            socket.create_connection((host, 53), timeout=1.5).close()
            ok = True
            break
        except OSError:
            pass
    _net = (time.monotonic(), ok)
    return ok


def local_target(text: str) -> tuple[Path, str] | None:
    """Si `text` es una carpeta o un .html del disco (o file://), devuelve (carpeta, ruta)."""
    from urllib.parse import unquote, urlparse
    t = text.strip().strip('"')
    if t.lower().startswith("file:"):
        u = urlparse(t)
        t = unquote(u.path)
        if len(t) > 2 and t[0] == "/" and t[2] == ":":  # /C:/... en Windows
            t = t[1:]
    try:
        p = Path(t).expanduser()
        if not p.exists():
            return None
    except (OSError, ValueError):
        return None
    p = p.resolve()
    if p.is_dir():
        return (p, "/")
    if p.suffix.lower() in (".html", ".htm"):
        return (p.parent, "/" if p.name.lower() == "index.html" else "/" + p.name)
    return None


@contextmanager
def static(folder: Path, need_index: bool = True) -> Iterator[str]:
    if need_index and not (folder / "index.html").exists():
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
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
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
    kw = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | NO_WINDOW} if sys.platform == "win32" \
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
        with static(project.dir, need_index="/" in project.routes) as base:
            yield base
    elif project.run:
        with _command(project.run, project.cwd, project.port, project.ready_timeout,
                      logs / f"{project.name}.log") as base:
            yield base
    else:
        yield project.base
