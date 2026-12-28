"""Servidor local de la interfaz. Solo escucha en 127.0.0.1."""
from __future__ import annotations

import asyncio
import json
import mimetypes
import threading
import time
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse
import sys

from . import capture, docs, pack, update
from .config import ConfigError, load

UI = Path(__file__).parent / "ui" / "index.html"
mimetypes.add_type("image/webp", ".webp")


class State:
    def __init__(self, cfg_path: str):
        self.cfg_path = cfg_path
        self.lock = threading.Lock()
        self.running = False
        self.cancel = False
        self.events: list[dict] = []
        self.total = 0
        self.done = 0
        self.seen = time.monotonic()  # última señal de vida de la ventana

    def push(self, e: dict) -> None:
        with self.lock:
            if e["type"] == "done":
                self.done += 1
            # progreso global de toda la tanda, no por proyecto
            e = {**e, "gi": self.done, "gn": self.total}
            self.events.append(e)


def stamp(out: Path) -> str:
    """Huella barata de la carpeta de capturas: cambia si se agrega, borra o reescribe una."""
    n = size = 0
    last = 0.0
    if out.exists():
        for f in out.rglob("*"):
            if f.suffix.lower() in (".png", ".webp"):
                st = f.stat()
                n += 1
                size += st.st_size
                last = max(last, st.st_mtime)
    return f"{n}-{size}-{last:.3f}"


def gallery(out: Path) -> list[dict]:
    items = []
    if not out.exists():
        return items
    for f in out.rglob("*"):
        if f.suffix.lower() in (".png", ".webp") and f.is_file():
            rel = f.relative_to(out).as_posix()
            parts = rel.split("/")
            route, _, vp = f.stem.rpartition("@")
            items.append({"file": rel, "project": parts[0],
                          "route": route or f.stem, "vp": vp if route else "",
                          "day": parts[1] if len(parts) > 2 else "",
                          "name": f.stem, "mtime": f.stat().st_mtime,
                          "kb": round(f.stat().st_size / 1024)})
    items.sort(key=lambda x: x["mtime"], reverse=True)
    return items


IDLE_EXIT = 150  # s sin la ventana abierta (los navegadores frenan los timers en segundo plano)


LOCAL = {"127.0.0.1", "localhost"}


def is_local(headers) -> bool:
    """Solo atiende a la propia interfaz. Sin esto, cualquier página abierta en el navegador
    podría mandar órdenes al servidor (borrar capturas, guardar archivos) o leer los repos
    con DNS rebinding."""
    if urlparse("//" + headers.get("Host", "")).hostname not in LOCAL:
        return False
    origin = headers.get("Origin")
    return origin is None or urlparse(origin).netloc == headers.get("Host")


def make_handler(state: State):
    class H(BaseHTTPRequestHandler):
        state = None  # se rellena abajo; el watchdog la lee
        def log_message(self, *a):  # silencio
            pass

        def _json(self, obj, code=200):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _cfg(self):
            return load(state.cfg_path)

        # ---------- documentación: los repos viven junto a la carpeta de oxyopes
        def _root(self) -> Path:
            return Path(state.cfg_path).resolve().parent.parent

        def _repo(self, name: str) -> Path:
            root = self._root()
            d = (root / (name or "")).resolve()
            if d.parent != root or not d.is_dir():
                raise ValueError(f"No encuentro el repo {name}")
            return d

        def _inrepo(self, d: Path, rel: str) -> Path:
            f = (d / (rel or "")).resolve()
            if not f.is_relative_to(d) or f == d:
                raise ValueError("Ruta fuera del repo")
            return f

        def _shots_for(self, names: list[str]) -> list[Path]:
            out = self._cfg().out
            res = []
            for rel in names:
                f = (out / rel).resolve()
                if f.is_relative_to(out) and f.is_file():
                    res.append(f)
            return res

        def _docs_get(self, path: str, q: dict):
            try:
                if path == "/api/docs/repos":
                    return self._json({"root": str(self._root()), "kinds": docs.kinds_info(),
                                       "docs": {k: list(v) for k, v in docs.DOCS.items()},
                                       "repos": docs.repos(self._root())})
                d = self._repo(q.get("name", ""))
                if path == "/api/docs/repo":
                    return self._json({"name": d.name, "kind": docs.detect(d), "files": docs.files(d),
                                       "tree": docs.tree(d), "desc": docs.describe(d), "git": (d / ".git").exists()})
                if path == "/api/docs/file":
                    f = self._inrepo(d, q.get("path", "README.md"))
                    return self._json({"path": q.get("path"), "exists": f.is_file(),
                                       "content": f.read_text(encoding="utf-8", errors="replace") if f.is_file() else ""})
            except ValueError as e:
                return self._json({"error": str(e)}, 400)
            self.send_error(404)

        def _docs_post(self, path: str, body: dict):
            try:
                if path == "/api/docs/new":
                    d = docs.scaffold(self._root(), body.get("name", ""), body.get("kind", ""), body.get("desc", ""))
                    return self._json({"ok": True, "name": d.name})
                d = self._repo(body.get("name", ""))
                if path == "/api/docs/template":
                    kind = body.get("kind") or docs.detect(d)
                    md = self._shot_md(d, body.get("shots", []))
                    doc = body.get("doc", "readme")
                    return self._json({"path": docs.DOCS[doc][1], "content": docs.render(doc, docs.context(d, kind, md))})
                if path == "/api/docs/shots":
                    return self._json({"md": self._shot_md(d, body.get("shots", []))})
                if path == "/api/docs/save":
                    rel = body.get("path") or "README.md"
                    if not rel.lower().endswith((".md", ".txt")):
                        raise ValueError("Solo se guardan documentos .md")
                    f = self._inrepo(d, rel)
                    f.parent.mkdir(parents=True, exist_ok=True)
                    if f.is_file():  # copia de seguridad de la versión anterior
                        bak = Path(state.cfg_path).resolve().parent / ".respaldos" / d.name / rel
                        bak.parent.mkdir(parents=True, exist_ok=True)
                        bak.write_bytes(f.read_bytes())
                    f.write_text(body.get("content", ""), encoding="utf-8", newline="\n")
                    return self._json({"ok": True, "path": rel})
                if path == "/api/docs/audit":
                    return self._json({"missing": docs.audit(body.get("content", ""), docs.detect(d))})
                if path == "/api/docs/changes":  # documentos con cambios sin commit
                    if not (d / ".git").exists():
                        return self._json({"git": False, "files": []})
                    r = _git(d, "status", "--porcelain", "-uall")
                    files = [l[3:].strip('"') for l in r.splitlines() if l[3:].lower().endswith((".md", ".txt", ".png", ".jpg", ".jpeg", ".webp"))]
                    return self._json({"git": True, "files": files})
                if path == "/api/docs/commit":
                    files = [str(self._inrepo(d, f).relative_to(d)) for f in body.get("files", [])]
                    msg = (body.get("message") or "").strip()
                    if not files or not msg:
                        raise ValueError("Falta el mensaje o los archivos")
                    _git(d, "add", "--", *files)
                    _git(d, "commit", "-m", msg, "--", *files)
                    return self._json({"ok": True, "commit": _git(d, "log", "-1", "--format=%h").strip()})
                if path == "/api/docs/reveal":
                    rel = body.get("path")
                    reveal(self._inrepo(d, rel) if rel and self._inrepo(d, rel).exists() else d)
                    return self._json({"ok": True})
            except (ValueError, KeyError) as e:
                return self._json({"error": str(e).strip("'")}, 400)
            self.send_error(404)

        def _shot_md(self, d: Path, names: list[str]) -> str:
            lines = []
            for f in self._shots_for(names):
                rel = f.relative_to(self._cfg().out)
                label = f"{rel.parts[0]}-{f.stem}"
                to = docs.copy_shot(d, f, label)
                route, _, vp = f.stem.rpartition("@")
                alt = f"{d.name} · {(route or f.stem).replace('index', 'inicio')}" + (f" ({vp})" if vp else "")
                lines.append(f"![{alt}]({to})")
            return "\n".join(lines)

        def do_GET(self):
            if not is_local(self.headers):
                return self.send_error(403)
            path = urlparse(self.path).path
            state.seen = time.monotonic()
            if path == "/":
                body = UI.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)
            elif path == "/icon.png":
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.end_headers()
                self.wfile.write((UI.parent / "icon.png").read_bytes())
            elif path == "/api/ping":
                self._json({"ok": True})
            elif path == "/api/stamp":
                self._json({"stamp": stamp(self._cfg().out)})
            elif path == "/api/version":
                self._json(update.version())
            elif path == "/api/update":
                self._json(update.check())
            elif path == "/api/projects":
                try:
                    cfg = self._cfg()
                except ConfigError as e:
                    return self._json({"error": str(e)}, 400)
                self._json({"viewports": {k: list(v) for k, v in cfg.viewports.items()},
                            "projects": [{"name": p.name, "base": p.source, "routes": p.routes,
                                          "mode": "run" if p.run else "dir" if p.dir else "url",
                                          "viewports": p.viewports}
                                         for p in cfg.projects.values()]})
            elif path == "/api/gallery":
                self._json(gallery(self._cfg().out))
            elif path == "/api/job":
                since = int(dict(q.split("=") for q in urlparse(self.path).query.split("&") if "=" in q).get("since", 0))
                with state.lock:
                    self._json({"running": state.running, "events": state.events[since:],
                                "next": len(state.events), "done": state.done, "total": state.total,
                                "cancel": state.cancel})
            elif path.startswith("/api/docs/"):
                q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
                return self._docs_get(path, q)
            elif path.startswith("/repo/"):
                try:
                    name, _, rel = unquote(path[len("/repo/"):]).partition("/")
                    f = self._inrepo(self._repo(name), rel)
                except ValueError:
                    return self.send_error(404)
                if not f.is_file():
                    return self.send_error(404)
                data = f.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", mimetypes.guess_type(f.name)[0] or "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)
            elif path.startswith("/shots/"):
                out = self._cfg().out
                f = (out / unquote(path[len("/shots/"):])).resolve()
                if not f.is_relative_to(out) or not f.is_file():
                    self.send_error(404)
                    return
                self.send_response(200)
                data = f.read_bytes()
                self.send_header("Content-Type", mimetypes.guess_type(f.name)[0] or "image/png")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "max-age=31536000, immutable")  # la URL lleva ?t=mtime
                self.end_headers()
                self.wfile.write(data)
                return
            else:
                self.send_error(404)

        def _pack(self, body: dict):
            out = self._cfg().out
            files = []
            for rel in body.get("files", []):
                f = (out / rel).resolve()
                if not f.is_relative_to(out) or not f.is_file():
                    return self._json({"error": f"No existe {rel}"}, 400)
                files.append(f)
            if not files:
                return self._json({"error": "No hay capturas seleccionadas"}, 400)
            if len(files) > 60:
                return self._json({"error": "Máximo 60 capturas por paquete"}, 400)

            labels = [f.relative_to(out).parts[0] + " / " + f.stem for f in files]
            names = [f.relative_to(out).as_posix() for f in files]
            title = body.get("title") or "Capturas"
            stamp = datetime.now().strftime("%Y%m%d-%H%M")
            slug = "".join(c if c.isalnum() or c in "-_" else "-" for c in title).strip("-") or "capturas"
            kind = body.get("kind")
            if kind == "sheet":
                data, ctype, fname = pack.contact_sheet(files, labels), "image/png", f"{slug}-{stamp}.png"
            elif kind == "zip":
                data, ctype, fname = pack.zip_pack(files, names), "application/zip", f"{slug}-{stamp}.zip"
            elif kind == "html":
                data, ctype, fname = pack.html_pack(files, labels, title), "text/html; charset=utf-8", f"{slug}-{stamp}.html"
            else:
                return self._json({"error": "kind debe ser sheet, zip o html"}, 400)

            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
            self.end_headers()
            self.wfile.write(data)

        def _files(self, path: str, body: dict):
            out = self._cfg().out
            files = []
            for rel in body.get("files", []):
                f = (out / rel).resolve()
                if not f.is_relative_to(out) or not f.is_file():
                    return self._json({"error": f"No existe {rel}"}, 400)
                files.append(f)
            if not files:
                return self._json({"error": "Nada seleccionado"}, 400)
            if path == "/api/reveal":
                reveal(files[0])
                return self._json({"ok": True})
            for f in files:
                f.unlink()
                # limpia carpetas de día/proyecto que quedaron vacías
                for d in (f.parent, f.parent.parent):
                    if d != out and d.is_relative_to(out) and not any(d.iterdir()):
                        d.rmdir()
            self._json({"ok": True, "n": len(files)})

        def do_POST(self):
            if not is_local(self.headers):
                return self.send_error(403)
            path = urlparse(self.path).path
            n = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(n) or b"{}")
            if path == "/api/pack":
                return self._pack(body)
            if path.startswith("/api/docs/"):
                return self._docs_post(path, body)
            if path == "/api/cancel":
                state.cancel = True
                return self._json({"ok": True})
            if path in ("/api/delete", "/api/reveal"):
                return self._files(path, body)
            if path == "/api/update":
                if state.running:
                    return self._json({"ok": False, "error": "Espera a que termine la captura"}, 409)
                res = update.apply()
                self._json(res, 200 if res["ok"] else 500)
                if res["ok"]:
                    threading.Thread(target=restart, args=(state,), daemon=True).start()
                return
            if path != "/api/snap":
                return self.send_error(404)
            with state.lock:
                if state.running:
                    return self._json({"error": "Ya hay una captura en curso"}, 409)
                state.running = True
                state.cancel = False
                state.events.clear()
                state.done = state.total = 0
            threading.Thread(target=run_job, args=(state, body), daemon=True).start()
            self._json({"ok": True})

    H.state = state
    return H


def run_job(state: State, req: dict) -> None:
    try:
        cfg = load(state.cfg_path)
        wanted = [v for v in req.get("viewports") or [] if v in cfg.viewports]
        if req.get("url"):
            vps = wanted or [req.get("viewport", "desktop")]
            state.total = len(vps)
            asyncio.run(capture.snap_urls(req["url"], cfg.out,
                                          {v: cfg.viewports[v] for v in vps}, state.push))
        else:
            names = [n for n in req.get("projects") or list(cfg.projects) if n in cfg.projects]
            for name in names:
                if wanted:
                    cfg.projects[name].viewports = wanted
            state.total = sum(len(cfg.projects[n].routes) * len(cfg.projects[n].viewports) for n in names)
            for name in names:
                if state.cancel:
                    break
                p = cfg.projects[name]
                try:
                    asyncio.run(capture.snap_project(cfg, p, state.push, lambda: state.cancel))
                except Exception as e:  # noqa: BLE001 — un proyecto caído no frena a los demás
                    state.push({"type": "fatal", "error": f"{name}: {str(e).splitlines()[0]}"})
    except Exception as e:  # noqa: BLE001
        state.push({"type": "fatal", "error": str(e).splitlines()[0]})
    finally:
        with state.lock:
            state.running = False


def restart(state: State) -> None:
    """Marca el relanzamiento y apaga el bucle; serve() relanza desde el hilo principal.
    (Un hilo daemon no puede hacerlo: muere en cuanto termina el hilo principal.)"""
    time.sleep(.4)  # que la respuesta llegue antes de cerrar
    state.relaunch = True
    state.server.shutdown()


def relaunch(state: State, port: int) -> bool:
    """Arranca Oxyopes de nuevo con el código actualizado, sin abrir otra ventana."""
    import os
    import subprocess
    exe = sys.executable
    if sys.platform == "win32" and not sys.stdout:
        exe = str(Path(exe).with_name("pythonw.exe"))
    # CREATE_NO_WINDOW y DETACHED_PROCESS no se pueden combinar: Windows rechaza el arranque
    flags = (subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP) if sys.platform == "win32" else 0
    try:
        subprocess.Popen([exe, "-m", "oxyopes", "-c", state.cfg_path, "ui", "--port", str(port),
                          "--no-open", "--watch"], cwd=os.getcwd(), creationflags=flags,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=sys.platform != "win32")
        return True
    except OSError:
        return False


def _git(d: Path, *args: str) -> str:
    """Corre git en el repo sin abrir consola; si falla, devuelve su mensaje como error."""
    import subprocess
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    r = subprocess.run(["git", "-C", str(d), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", creationflags=flags, timeout=60)
    if r.returncode:
        raise ValueError((r.stderr or r.stdout).strip().splitlines()[-1] if (r.stderr or r.stdout).strip() else "git falló")
    return r.stdout


def reveal(f: Path) -> None:
    """Abre el explorador de archivos con la captura marcada."""
    import subprocess
    import sys
    if sys.platform == "win32":
        subprocess.Popen(["explorer", "/select,", str(f)])
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", str(f)])
    else:
        subprocess.Popen(["xdg-open", str(f.parent)])


def open_window(url: str) -> None:
    """En Windows abre Edge o Chrome en modo app (ventana propia, sin pestañas ni barra)."""
    import os
    import shutil
    import subprocess
    import sys
    if sys.platform == "win32":
        pf = [os.environ.get(k, "") for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
        cands = [os.path.join(b, *rel) for b in pf if b for rel in (
            ("Microsoft", "Edge", "Application", "msedge.exe"),
            ("Google", "Chrome", "Application", "chrome.exe"))]
        for exe in cands:
            if os.path.exists(exe):
                subprocess.Popen([exe, f"--app={url}", "--window-size=1400,900"])
                return
    else:
        for name in ("chromium", "google-chrome", "chromium-browser"):
            if shutil.which(name):
                subprocess.Popen([name, f"--app={url}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
    webbrowser.open(url)


def serve(cfg_path: str, port: int = 4747, open_browser: bool = True, watch: bool = False) -> None:
    load(cfg_path)  # falla temprano si el config está mal
    url = f"http://127.0.0.1:{port}"
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(State(cfg_path)))
    except OSError:
        # Ya hay un Oxyopes abierto: solo se muestra la ventana
        if open_browser:
            open_window(url)
        return
    state = srv.RequestHandlerClass.state
    state.server = srv
    state.cfg_path = str(Path(cfg_path).resolve())
    if sys.stdout:
        print(f"  Oxyopes en {url}  (cierra esta ventana para salir)")
    if open_browser:
        open_window(url)
    if open_browser or watch:
        # Sin consola (pythonw) no hay ventana que cerrar: el servidor se apaga solo
        # cuando la interfaz deja de dar señales y no hay una captura en curso.
        def watchdog():
            while True:
                time.sleep(15)
                if time.monotonic() - state.seen > IDLE_EXIT and not state.running:
                    srv.shutdown()
                    return
        threading.Thread(target=watchdog, daemon=True).start()
    while True:
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            return
        if not getattr(state, "relaunch", False):
            return
        srv.server_close()
        if relaunch(state, port):
            return
        # No se pudo relanzar: se sigue atendiendo con el código cargado en vez de quedar apagado
        state.relaunch = False
        srv = state.server = ThreadingHTTPServer(("127.0.0.1", port), srv.RequestHandlerClass)
