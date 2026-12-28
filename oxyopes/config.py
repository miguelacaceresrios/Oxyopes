"""Carga y validación de oxyopes.toml."""
from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_VIEWPORTS = {
    "desktop": (1440, 900),
    "tablet": (834, 1112),
    "mobile": (390, 844),
}


@dataclass
class Project:
    name: str
    base: str                       # URL fija, o la que da el servidor local
    routes: list[str]
    viewports: list[str]
    delay: int = 500
    hide: list[str] = field(default_factory=list)
    unfix: bool = False
    format: str = "png"
    dir: Path | None = None         # carpeta estática a servir
    run: str | None = None          # comando que levanta el proyecto
    cwd: Path | None = None
    port: int = 0
    ready_timeout: int = 120
    scale: float = 1                # 2 = captura nítida tipo pantalla retina

    @property
    def source(self) -> str:
        if self.dir:
            return f"carpeta · {self.dir.name}"
        if self.run:
            return f"{self.run.split()[0]} · :{self.port}"
        return self.base


@dataclass
class Config:
    path: Path
    out: Path
    viewports: dict[str, tuple[int, int]]
    projects: dict[str, Project]
    missing: dict[str, str] = field(default_factory=dict)  # proyectos sin su carpeta en este equipo


class ConfigError(ValueError):
    pass


def _path(root: Path, value: str) -> Path:
    p = Path(value).expanduser()
    return (p if p.is_absolute() else root / p).resolve()


def load(path: str | Path = "oxyopes.toml") -> Config:
    path = Path(path).resolve()
    if not path.exists():
        raise ConfigError(f"No existe {path}")
    data = tomllib.loads(path.read_text(encoding="utf-8"))

    d = data.get("defaults", {})
    viewports = dict(DEFAULT_VIEWPORTS)
    for k, v in data.get("viewports", {}).items():
        if not (isinstance(v, list) and len(v) == 2 and all(isinstance(n, int) and n > 0 for n in v)):
            raise ConfigError(f"viewport '{k}' debe ser [ancho, alto]")
        viewports[k] = (v[0], v[1])

    projects: dict[str, Project] = {}
    missing: dict[str, str] = {}
    for name, p in data.get("projects", {}).items():
        modes = [k for k in ("base", "dir", "run") if k in p]
        if len(modes) != 1:
            raise ConfigError(f"proyecto '{name}': usa exactamente uno de base, dir o run")
        folder = _path(path.parent, p["dir"]) if "dir" in p else None
        page_route = None
        if folder and folder.is_file() and folder.suffix.lower() in (".html", ".htm"):
            # dir = "../sitio/pagina.html": se sirve su carpeta y se captura ese archivo
            page_route = "/" if folder.name.lower() == "index.html" else "/" + folder.name
            folder = folder.parent
        cwd = _path(path.parent, p.get("cwd", ".")) if "run" in p else None
        # Las carpetas cambian de un equipo a otro: que falte una no impide usar el resto.
        absent = next((f for f in (folder, cwd) if f and not f.is_dir()), None)
        if absent:
            missing[name] = f"no existe la carpeta {absent}"
            continue
        if "run" in p and not isinstance(p.get("port"), int):
            raise ConfigError(f"proyecto '{name}': con run hay que indicar port")
        vps = p.get("viewports", d.get("viewports", ["desktop"]))
        for vp in vps:
            if vp not in viewports:
                raise ConfigError(f"proyecto '{name}': viewport desconocido '{vp}'")
        fmt = p.get("format", d.get("format", "png"))
        if fmt not in ("png", "webp"):
            raise ConfigError(f"proyecto '{name}': format debe ser png o webp")
        projects[name] = Project(
            name=name,
            base=p.get("base", "").rstrip("/"),
            routes=p.get("routes", [page_route or "/"]),
            viewports=vps,
            delay=int(p.get("delay", d.get("delay", 500))),
            hide=list(d.get("hide", [])) + list(p.get("hide", [])),
            unfix=bool(p.get("unfix", d.get("unfix", False))),
            format=fmt,
            dir=folder,
            run=p.get("run"),
            cwd=cwd,
            port=int(p.get("port", 0)),
            ready_timeout=int(p.get("ready_timeout", d.get("ready_timeout", 120))),
            scale=float(p.get("scale", d.get("scale", 1))),
        )

    out = (path.parent / d.get("out", "capturas")).resolve()
    return Config(path=path, out=out, viewports=viewports, projects=projects, missing=missing)
