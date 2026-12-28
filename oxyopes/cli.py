"""Entrada de consola: `oxyopes` abre la interfaz; los subcomandos sirven para scripts."""
from __future__ import annotations

import argparse
import asyncio
import sys

from . import capture
from .config import ConfigError, load


def main() -> None:
    ap = argparse.ArgumentParser(prog="oxyopes", description="Capturas de página completa.")
    ap.add_argument("-c", "--config", default="oxyopes.toml")
    sub = ap.add_subparsers(dest="cmd")

    ui = sub.add_parser("ui", help="abre la interfaz (por defecto)")
    ui.add_argument("--port", type=int, default=4747)
    ui.add_argument("--no-open", action="store_true")
    ui.add_argument("--watch", action="store_true", help="apagarse al cerrar la ventana aunque no la abra")

    s = sub.add_parser("snap", help="captura uno o más proyectos")
    s.add_argument("projects", nargs="*")
    s.add_argument("--all", action="store_true")

    u = sub.add_parser("url", help="captura una URL suelta")
    u.add_argument("url")
    u.add_argument("--viewport", default="desktop")

    sub.add_parser("list", help="lista los proyectos del config")

    a = ap.parse_args()
    try:
        cfg = load(a.config)
    except ConfigError as e:
        sys.exit(f"config: {e}")

    if a.cmd in (None, "ui"):
        from .server import serve
        serve(a.config, getattr(a, "port", 4747), not getattr(a, "no_open", False), getattr(a, "watch", False))
    elif a.cmd == "list":
        for p in cfg.projects.values():
            print(f"{p.name:<20} {p.source}  [{len(p.routes)} rutas · {', '.join(p.viewports)}]")
        for name, why in cfg.missing.items():
            print(f"{name:<20} omitido: {why}")
    elif a.cmd == "snap":
        names = list(cfg.projects) if a.all or not a.projects else a.projects
        for n in names:
            if n in cfg.missing:
                sys.exit(f"proyecto '{n}': {cfg.missing[n]}")
            if n not in cfg.projects:
                sys.exit(f"proyecto desconocido: {n}")

        def log(e):
            if e["type"] == "boot":
                print(f"  …  levantando {e['project']}: {e['detail']}")
            if e["type"] == "done":
                mark = "ok " if not e["error"] else "ERR"
                print(f"  {mark} {e['i']}/{e['n']}  {e['project']}{e['route']} @{e['viewport']}"
                      + (f"  — {e['error']}" if e["error"] else ""))
        for n in names:
            try:
                asyncio.run(capture.snap_project(cfg, cfg.projects[n], log))
            except Exception as e:  # noqa: BLE001
                print(f"  ERR {n}: {str(e).splitlines()[0]}")
        print(f"  listo → {cfg.out}")
    elif a.cmd == "url":
        if a.viewport not in cfg.viewports:
            sys.exit(f"viewport desconocido: {a.viewport}")
        dest = asyncio.run(capture.snap_url(a.url, cfg.out, cfg.viewports[a.viewport], a.viewport))
        print(f"  listo → {dest}")


if __name__ == "__main__":
    main()
