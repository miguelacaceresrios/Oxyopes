"""Documentación rápida: tipos de repo, plantillas de README/docs y estructura de repos nuevos."""
from __future__ import annotations

import json
import re
import shutil
from datetime import date
from pathlib import Path

SKIP = {".git", "node_modules", "target", "dist", "build", "__pycache__", ".venv", "venv", ".next",
        ".idea", ".vscode", "vendor", ".cache", "coverage", "capturas", "shots"}

# ---------------------------------------------------------------- tipos de repo
# Cada tipo: cómo se reconoce, qué se instala/corre y qué estructura tiene un repo nuevo.
KINDS: dict[str, dict] = {
    "go-web": {
        "label": "App web en Go", "icon": "globe", "lang": "go",
        "about": "Servidor Go que sirve páginas (templates o estáticos).",
        "reqs": "- Go 1.22 o superior",
        "install": "go mod download", "run": "go run ./cmd/{{slug}}",
        "files": {
            "go.mod": "module {{slug}}\n\ngo 1.22\n",
            "cmd/{{slug}}/main.go": 'package main\n\nimport (\n\t"log"\n\t"net/http"\n\n\t"{{slug}}/internal/web"\n)\n\nfunc main() {\n\taddr := ":8080"\n\tlog.Printf("{{name}} en http://localhost%s", addr)\n\tlog.Fatal(http.ListenAndServe(addr, web.Routes()))\n}\n',
            "internal/web/routes.go": 'package web\n\nimport "net/http"\n\nfunc Routes() http.Handler {\n\tmux := http.NewServeMux()\n\tmux.Handle("GET /static/", http.StripPrefix("/static/", http.FileServer(http.Dir("web/static"))))\n\tmux.HandleFunc("GET /", func(w http.ResponseWriter, r *http.Request) {\n\t\thttp.ServeFile(w, r, "web/templates/index.html")\n\t})\n\treturn mux\n}\n',
            "web/templates/index.html": '<!DOCTYPE html>\n<html lang="es">\n<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{{name}}</title><link rel="stylesheet" href="/static/css/main.css"></head>\n<body>\n  <h1>{{name}}</h1>\n  <p>{{desc}}</p>\n</body>\n</html>\n',
            "web/static/css/main.css": "body { font: 16px/1.5 system-ui, sans-serif; margin: 2rem; }\n",
            "web/static/js/.gitkeep": "",
            ".gitignore": "/bin/\n*.exe\n.env\n",
        },
    },
    "go-api": {
        "label": "API en Go", "icon": "gear", "lang": "go",
        "about": "Servicio HTTP en Go que responde JSON (sin interfaz).",
        "reqs": "- Go 1.22 o superior",
        "install": "go mod download", "run": "go run ./cmd/{{slug}}",
        "extra": "## Endpoints\n\n| Método | Ruta | Qué hace |\n|---|---|---|\n| GET | `/health` | Comprueba que el servicio está vivo |\n| POST | `/…` | … |\n",
        "files": {
            "go.mod": "module {{slug}}\n\ngo 1.22\n",
            "cmd/{{slug}}/main.go": 'package main\n\nimport (\n\t"log"\n\t"net/http"\n\n\t"{{slug}}/internal/api"\n)\n\nfunc main() {\n\taddr := ":8080"\n\tlog.Printf("{{name}} escuchando en %s", addr)\n\tlog.Fatal(http.ListenAndServe(addr, api.Routes()))\n}\n',
            "internal/api/routes.go": 'package api\n\nimport (\n\t"encoding/json"\n\t"net/http"\n)\n\nfunc Routes() http.Handler {\n\tmux := http.NewServeMux()\n\tmux.HandleFunc("GET /health", func(w http.ResponseWriter, r *http.Request) {\n\t\tjson.NewEncoder(w).Encode(map[string]string{"status": "ok"})\n\t})\n\treturn mux\n}\n',
            "internal/store/.gitkeep": "",
            ".env.example": "PORT=8080\n",
            ".gitignore": "/bin/\n*.exe\n.env\n*.db\n",
        },
    },
    "web-static": {
        "label": "Sitio estático", "icon": "leaf", "lang": "",
        "about": "HTML, CSS y JS sin build: se abre directo o se sirve tal cual.",
        "reqs": "- Un navegador. Nada que instalar.",
        "install": "", "run": "abre index.html (o: npx serve .)",
        "extra": "## Publicar\n\nSube la carpeta tal cual a GitHub Pages, Netlify o cualquier hosting estático.\n",
        "files": {
            "index.html": '<!DOCTYPE html>\n<html lang="es">\n<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{{name}}</title><link rel="stylesheet" href="css/main.css"></head>\n<body>\n  <h1>{{name}}</h1>\n  <p>{{desc}}</p>\n  <script type="module" src="js/main.js"></script>\n</body>\n</html>\n',
            "css/main.css": "body { font: 16px/1.5 system-ui, sans-serif; margin: 2rem; }\n",
            "js/main.js": "// {{name}}\n",
            "assets/.gitkeep": "",
        },
    },
    "node-web": {
        "label": "App web con Node", "icon": "globe", "lang": "bash",
        "about": "Proyecto con package.json (Vite, React, Next, Express…).",
        "reqs": "- Node 20 o superior",
        "install": "npm install", "run": "npm run dev",
        "files": {
            "package.json": '{\n  "name": "{{slug}}",\n  "version": "0.1.0",\n  "private": true,\n  "type": "module",\n  "description": "{{desc}}",\n  "scripts": {\n    "dev": "vite",\n    "build": "vite build",\n    "preview": "vite preview"\n  },\n  "devDependencies": {\n    "vite": "^5.0.0"\n  }\n}\n',
            "index.html": '<!DOCTYPE html>\n<html lang="es">\n<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{{name}}</title></head>\n<body>\n  <div id="app"></div>\n  <script type="module" src="/src/main.js"></script>\n</body>\n</html>\n',
            "src/main.js": 'import "./style.css";\n\ndocument.querySelector("#app").innerHTML = `<h1>{{name}}</h1><p>{{desc}}</p>`;\n',
            "src/style.css": "body { font: 16px/1.5 system-ui, sans-serif; margin: 2rem; }\n",
            "public/.gitkeep": "",
            ".gitignore": "node_modules/\ndist/\n.env\n",
        },
    },
    "extension": {
        "label": "Extensión de navegador", "icon": "puzzle", "lang": "",
        "about": "Extensión para Chrome/Edge (Manifest V3).",
        "reqs": "- Chrome o Edge",
        "install": "", "run": "chrome://extensions → Modo desarrollador → Cargar descomprimida → esta carpeta",
        "extra": "## Cargar en el navegador\n\n1. Abre `chrome://extensions` (o `edge://extensions`).\n2. Activa **Modo de desarrollador**.\n3. **Cargar descomprimida** y elige esta carpeta.\n",
        "files": {
            "manifest.json": '{\n  "manifest_version": 3,\n  "name": "{{name}}",\n  "version": "0.1.0",\n  "description": "{{desc}}",\n  "action": { "default_popup": "src/popup/popup.html" },\n  "background": { "service_worker": "src/background.js", "type": "module" },\n  "content_scripts": [{ "matches": ["<all_urls>"], "js": ["src/content.js"] }],\n  "icons": { "128": "icons/128.png" }\n}\n',
            "src/background.js": "// {{name}}: trabajo en segundo plano\n",
            "src/content.js": "// {{name}}: corre dentro de las páginas\n",
            "src/popup/popup.html": '<!DOCTYPE html>\n<html lang="es"><head><meta charset="utf-8"><link rel="stylesheet" href="popup.css"></head>\n<body><h1>{{name}}</h1><script src="popup.js"></script></body></html>\n',
            "src/popup/popup.css": "body { width: 280px; font: 14px system-ui, sans-serif; margin: 12px; }\n",
            "src/popup/popup.js": "",
            "icons/.gitkeep": "",
        },
    },
    "rust": {
        "label": "Rust", "icon": "gear", "lang": "bash",
        "about": "Programa o herramienta en Rust (cargo).",
        "reqs": "- Rust estable (rustup)",
        "install": "cargo build", "run": "cargo run",
        "files": {
            "Cargo.toml": '[package]\nname = "{{slug}}"\nversion = "0.1.0"\nedition = "2021"\ndescription = "{{desc}}"\n\n[dependencies]\n',
            "src/main.rs": 'fn main() {\n    println!("{{name}}");\n}\n',
            ".gitignore": "/target\n",
        },
    },
    "python": {
        "label": "Python", "icon": "gear", "lang": "bash",
        "about": "Paquete o herramienta en Python.",
        "reqs": "- Python 3.11 o superior",
        "install": "pip install -e .", "run": "python -m {{module}}",
        "files": {
            "pyproject.toml": '[project]\nname = "{{slug}}"\nversion = "0.1.0"\ndescription = "{{desc}}"\nrequires-python = ">=3.11"\ndependencies = []\n\n[build-system]\nrequires = ["setuptools>=68"]\nbuild-backend = "setuptools.build_meta"\n',
            "{{module}}/__init__.py": '"""{{name}}: {{desc}}"""\n',
            "{{module}}/__main__.py": 'def main() -> None:\n    print("{{name}}")\n\n\nif __name__ == "__main__":\n    main()\n',
            "tests/.gitkeep": "",
            ".gitignore": "__pycache__/\n*.egg-info/\n.venv/\n",
        },
    },
    "godot": {
        "label": "Juego en Godot", "icon": "star", "lang": "",
        "about": "Juego o prototipo hecho en Godot 4.",
        "reqs": "- Godot 4.x", "install": "", "run": "Abre project.godot con Godot y pulsa F5",
        "extra": "## Controles\n\n| Tecla | Acción |\n|---|---|\n| … | … |\n\n## Exportar\n\nProyecto → Exportar… y elige la plataforma.\n",
        "files": {
            "project.godot": 'config_version=5\n\n[application]\n\nconfig/name="{{name}}"\nconfig/description="{{desc}}"\nrun/main_scene="res://scenes/main.tscn"\n',
            "scenes/.gitkeep": "", "scripts/.gitkeep": "", "assets/sprites/.gitkeep": "", "assets/audio/.gitkeep": "",
            "addons/.gitkeep": "", ".gitignore": ".godot/\n/export/\n",
        },
    },
    "monorepo": {
        "label": "Monorepo (varias apps)", "icon": "grid", "lang": "bash",
        "about": "Un repo con varias apps o paquetes que se despliegan juntos.",
        "reqs": "- Lo que pida cada app (ver su README)", "install": "", "run": "",
        "extra": "## Apps\n\n| App | Carpeta | Qué es |\n|---|---|---|\n| … | `apps/…` | … |\n\n## Desplegar\n\nVer `deploy/`.\n",
        "files": {"apps/.gitkeep": "", "packages/.gitkeep": "", "deploy/.gitkeep": "", "docs/.gitkeep": "", ".gitignore": "node_modules/\n.env\n"},
    },
    "workspace": {
        "label": "Espacio de trabajo", "icon": "folder", "lang": "",
        "about": "Carpeta que agrupa varios repos relacionados.",
        "reqs": "", "install": "", "run": "",
        "extra": "## Repos\n\n| Repo | Qué es |\n|---|---|\n| … | … |\n",
        "files": {"docs/.gitkeep": ""},
    },
    "mod": {
        "label": "Mod o menú de juego", "icon": "star", "lang": "",
        "about": "Mod, menú o script para un juego.",
        "reqs": "- El juego instalado\n- El cargador de mods que use (si aplica)",
        "install": "", "run": "",
        "extra": "## Instalar el mod\n\n1. Descarga la última versión.\n2. Copia los archivos en la carpeta de mods del juego.\n3. Abre el juego.\n\n## Controles\n\n| Tecla | Acción |\n|---|---|\n| … | … |\n",
        "files": {
            "src/.gitkeep": "", "assets/.gitkeep": "", "docs/.gitkeep": "",
        },
    },
    "docs": {
        "label": "Documentación u otro", "icon": "doc", "lang": "",
        "about": "Repo de notas, guías o contexto.",
        "reqs": "", "install": "", "run": "",
        "files": {"docs/.gitkeep": ""},
    },
}


README_NAMES = ("README.md", "readme.md", "Readme.md", "LEEME.md")


def detect(d: Path, _depth: int = 0) -> str:
    has = lambda n: (d / n).exists()
    low = d.name.lower()
    if has("project.godot") or has(".godot"):
        return "godot"
    if has("apps") and (has("deploy") or has("packages") or has("pnpm-workspace.yaml")):
        return "monorepo"
    if has("manifest.json") or "extension" in low:
        return "extension"
    if has("go.mod"):
        web = any(has(x) for x in ("web", "static", "templates", "public", "ui")) or any(d.glob("*.html"))
        return "go-web" if web else "go-api"
    if has("Cargo.toml"):
        return "rust"
    if has("pyproject.toml") or has("requirements.txt") or has("setup.py") or any(d.glob("*.py")):
        return "python"
    if has("package.json"):
        return "node-web"
    if has("index.html") or any(d.glob("*.html")):
        return "web-static"
    try:
        subs = [k for k in d.iterdir() if k.is_dir() and not k.name.startswith(".")]
    except OSError:
        subs = []
    if sum(1 for k in subs if any((k / m).exists() for m in (".git", "go.mod", "package.json", "Cargo.toml", "README.md"))) >= 2:
        return "workspace"
    if any(w in low for w in ("menu", "mod", "aimbot")):
        return "mod"
    # zip descomprimido: todo vive en una sola subcarpeta (p. ej. proyecto-master/proyecto-master/)
    inner = [k for k in subs if k.name not in SKIP]
    files_here = [k for k in d.iterdir() if k.is_file() and not k.name.startswith(".")] if subs is not None else []
    if len(inner) == 1 and len(files_here) <= 2 and _depth < 2:
        return detect(inner[0], _depth + 1)
    return "docs"


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "proyecto"


def describe(d: Path) -> str:
    """Una línea que describe el repo: de package.json, pyproject o el primer párrafo del README."""
    try:
        if (d / "package.json").exists():
            v = json.loads((d / "package.json").read_text(encoding="utf-8")).get("description")
            if v:
                return v
    except Exception:
        pass
    for f in README_NAMES:
        p = d / f
        if p.exists():
            for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
                t = line.strip()
                if t and not t.startswith(("#", "<", "!", "[", "|", "```", "---", ">")):
                    return re.sub(r"[*_`]", "", t)[:200]
    return ""


def repos(root: Path) -> list[dict]:
    out = []
    for d in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if not d.is_dir() or d.name.startswith((".", "$", "_")):
            continue
        try:
            if not any(d.iterdir()):
                continue  # carpeta vacía
        except OSError:
            continue
        k = detect(d)
        readme = next((f for f in README_NAMES if (d / f).exists()), None)
        size = (d / readme).stat().st_size if readme else 0
        miss = audit((d / readme).read_text(encoding="utf-8", errors="replace"), k) if readme else []
        out.append({"name": d.name, "kind": k, "git": (d / ".git").exists(), "readme": readme,
                    "readme_kb": round(size / 1024, 1), "thin": size < 600 or bool(miss), "missing": miss,
                    "desc": describe(d)})
    return out


# Secciones que un README de código necesita para que otro pueda usarlo sin preguntar
NEEDS = {
    "Instalar": r"instal|requisit|setup|empezar|getting started|descarg",
    "Uso": r"\buso\b|usar|correr|ejecutar|c[oó]mo se usa|usage|run|desarroll|arrancar",
}
NO_CODE = {"docs", "workspace"}


def audit(text: str, kind: str) -> list[str]:
    """Devuelve las secciones clave que le faltan al README (por sus títulos)."""
    if kind in NO_CODE:
        return []
    heads = " ".join(re.findall(r"^#{1,4}\s+(.+)$", text, re.M)).lower()
    return [name for name, pat in NEEDS.items() if not re.search(pat, heads)]


def tree(d: Path, depth: int = 2, limit: int = 40) -> str:
    lines: list[str] = [d.name + "/"]

    def walk(p: Path, pre: str, lvl: int):
        if len(lines) >= limit:
            return
        try:
            kids = sorted([k for k in p.iterdir() if k.name not in SKIP and not k.name.startswith(".")],
                          key=lambda k: (k.is_file(), k.name.lower()))
        except OSError:
            return
        for i, k in enumerate(kids):
            if len(lines) >= limit:
                lines.append(pre + "└── …")
                return
            last = i == len(kids) - 1
            lines.append(pre + ("└── " if last else "├── ") + k.name + ("/" if k.is_dir() else ""))
            if k.is_dir() and lvl < depth:
                walk(k, pre + ("    " if last else "│   "), lvl + 1)

    walk(d, "", 1)
    return "\n".join(lines)


def files(d: Path) -> list[str]:
    """Documentos editables del repo."""
    found = []
    for p in [*README_NAMES, "CHANGELOG.md", "NOVEDADES.md", "CONTRIBUTING.md"]:
        if (d / p).exists():
            found.append(p)
    if (d / "docs").is_dir():
        found += sorted(f.relative_to(d).as_posix() for f in (d / "docs").rglob("*.md"))[:30]
    return found


# ---------------------------------------------------------------- plantillas de documentos
DOCS = {
    "readme": ("README completo", "README.md"),
    "readme-min": ("README mínimo", "README.md"),
    "changelog": ("CHANGELOG", "CHANGELOG.md"),
    "contributing": ("Cómo colaborar", "CONTRIBUTING.md"),
    "arquitectura": ("Arquitectura", "docs/ARQUITECTURA.md"),
    "uso": ("Guía de uso", "docs/USO.md"),
}


def _block(lang: str, code: str) -> str:
    return f"```{lang}\n{code}\n```" if code else ""


def render(doc: str, ctx: dict) -> str:
    k = KINDS[ctx["kind"]]
    v = {**ctx}
    fill = lambda s: re.sub(r"\{\{(\w+)\}\}", lambda m: str(v.get(m.group(1), "")), s)
    install, run = fill(k["install"]), fill(k["run"])
    shots = ctx.get("shots") or ""
    sec = lambda title, body: f"## {title}\n\n{body}\n\n" if body.strip() else ""
    if doc == "readme":
        return (f"# {v['name']}\n\n{v['desc'] or k['about']}\n\n"
                + (shots + "\n\n" if shots else "")
                + "## Qué hace\n\n- \n- \n- \n\n"
                + sec("Requisitos", k["reqs"])
                + sec("Instalar", _block("bash", install))
                + sec("Usar", _block("bash", run) if run.startswith(("npm", "go ", "cargo", "python", "npx")) else run)
                + (k.get("extra", "") + "\n" if k.get("extra") else "")
                + sec("Estructura", _block("", v["tree"]))
                + f"## Licencia\n\nMIT © {v['year']}\n")
    if doc == "readme-min":
        return (f"# {v['name']}\n\n{v['desc'] or k['about']}\n\n"
                + (shots + "\n\n" if shots else "")
                + sec("Usar", "\n".join(x for x in (_block("bash", install), _block("bash", run) if run else "") if x)))
    if doc == "changelog":
        return (f"# Cambios\n\nTodos los cambios importantes de {v['name']}.\n\n"
                f"## [Sin publicar]\n\n### Agregado\n- \n\n### Cambiado\n- \n\n### Arreglado\n- \n\n"
                f"## [0.1.0] · {date.today().isoformat()}\n\n- Primera versión.\n")
    if doc == "contributing":
        return (f"# Cómo colaborar en {v['name']}\n\n"
                + sec("Preparar el entorno", "\n".join(x for x in (k["reqs"], _block("bash", install)) if x))
                + sec("Correrlo", _block("bash", run) if run else "")
                + "## Ramas y commits\n\n- Una rama por cambio: `feat/…`, `fix/…`, `docs/…`.\n- Commits cortos en presente: \"Agrega filtro por fecha\".\n- Abre un pull request hacia `main` y pide revisión.\n\n"
                + "## Antes de subir\n\n- [ ] Corre y se ve bien.\n- [ ] README al día si cambió cómo se usa.\n- [ ] Sin claves ni `.env` en el commit.\n")
    if doc == "arquitectura":
        return (f"# Arquitectura de {v['name']}\n\n{k['about']}\n\n"
                "## Piezas\n\n| Pieza | Dónde | Qué hace |\n|---|---|---|\n| … | `…` | … |\n\n"
                "## Flujo\n\n1. \n2. \n3. \n\n"
                + sec("Carpetas", _block("", v["tree"]))
                + "## Decisiones\n\n- **…**: por qué se eligió así.\n")
    if doc == "uso":
        return (f"# Cómo usar {v['name']}\n\n"
                + (shots + "\n\n" if shots else "")
                + sec("Arrancar", _block("bash", run) if run else "")
                + "## Tareas comunes\n\n### …\n\n1. \n2. \n\n## Problemas frecuentes\n\n| Pasa esto | Haz esto |\n|---|---|\n| … | … |\n")
    raise KeyError(doc)


def context(d: Path, kind: str | None = None, shots: str = "") -> dict:
    k = kind or detect(d)
    return {"name": d.name, "slug": slug(d.name), "module": slug(d.name).replace("-", "_"),
            "desc": describe(d), "kind": k, "tree": tree(d), "year": date.today().year, "shots": shots}


# ---------------------------------------------------------------- repos nuevos
def scaffold(root: Path, name: str, kind: str, desc: str) -> Path:
    name = name.strip()
    if not name or any(c in name for c in '\\/:*?"<>|') or name.startswith("."):
        raise ValueError("Nombre de carpeta no válido")
    if kind not in KINDS:
        raise ValueError("Tipo de repo desconocido")
    d = root / name
    if d.exists():
        raise ValueError(f"Ya existe una carpeta llamada {name}")
    ctx = {"name": name, "slug": slug(name), "module": slug(name).replace("-", "_"), "desc": desc, "kind": kind,
           "year": date.today().year, "shots": ""}
    fill = lambda s: re.sub(r"\{\{(\w+)\}\}", lambda m: str(ctx.get(m.group(1), "")), s)
    d.mkdir(parents=True)
    for rel, body in KINDS[kind]["files"].items():
        f = d / fill(rel)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(fill(body), encoding="utf-8")
    ctx["tree"] = tree(d)
    (d / "README.md").write_text(render("readme", ctx), encoding="utf-8")
    (d / "CHANGELOG.md").write_text(render("changelog", ctx), encoding="utf-8")
    return d


def kinds_info() -> dict:
    out = {}
    for key, k in KINDS.items():
        ctx = {"name": "mi-proyecto", "slug": "mi-proyecto", "module": "mi_proyecto"}
        fill = lambda s: re.sub(r"\{\{(\w+)\}\}", lambda m: ctx.get(m.group(1), ""), s)
        paths = sorted({fill(p) for p in k["files"]} | {"README.md", "CHANGELOG.md"})
        out[key] = {"label": k["label"], "icon": k["icon"], "about": k["about"], "files": paths,
                    "run": fill(k["run"]), "install": k["install"]}
    return out


def copy_shot(repo: Path, shot: Path, label: str) -> str:
    dst = repo / "docs" / "capturas"
    dst.mkdir(parents=True, exist_ok=True)
    name = slug(label) + shot.suffix.lower()
    shutil.copy2(shot, dst / name)
    return f"docs/capturas/{name}"
