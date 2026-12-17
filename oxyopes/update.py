"""Actualizaciones desde el repositorio git del que se instaló Oxyopes."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _git(*args: str, timeout: int = 20) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout, creationflags=NO_WINDOW)


def version() -> dict:
    """Commit actual, o vacío si no es un clon de git."""
    try:
        r = _git("log", "-1", "--format=%h|%cs|%s")
    except (OSError, subprocess.TimeoutExpired):
        return {}
    if r.returncode:
        return {}
    h, d, s = (r.stdout.strip().split("|", 2) + ["", "", ""])[:3]
    return {"hash": h, "date": d, "subject": s}


def check() -> dict:
    """Trae el remoto y cuenta los commits que faltan. Sin red, responde sin error ruidoso."""
    v = version()
    if not v:
        return {"available": False, "reason": "no es un clon de git"}
    try:
        f = _git("fetch", "--quiet", timeout=15)
    except subprocess.TimeoutExpired:
        return {"available": True, "behind": 0, "offline": True, **v}
    if f.returncode:
        return {"available": True, "behind": 0, "offline": True, **v}
    r = _git("log", "--format=%h|%s", "HEAD..@{u}")
    if r.returncode:
        return {"available": False, "reason": "la rama no sigue a un remoto", **v}
    commits = [dict(zip(("hash", "subject"), line.split("|", 1))) for line in r.stdout.splitlines() if line]
    return {"available": True, "behind": len(commits), "commits": commits[:15], **v}


def apply() -> dict:
    """git pull guardando aparte lo local; reinstala si cambió pyproject.toml."""
    before = _git("rev-parse", "HEAD").stdout.strip()
    r = _git("pull", "--ff-only", "--autostash", "--quiet", timeout=90)
    if r.returncode:
        out = (r.stderr or r.stdout).strip()
        if "fast-forward" in out or "divergent" in out or "diverg" in out:
            return {"ok": False, "error": "Tienes commits propios que no están en GitHub: actualiza a mano con git pull"}
        if "conflict" in out.lower():
            return {"ok": False, "error": "Tus cambios locales chocan con la versión nueva: revisa con git status"}
        lines = out.splitlines()
        return {"ok": False, "error": lines[-1] if lines else "git pull falló"}
    changed = _git("diff", "--name-only", before, "HEAD").stdout.split()
    if "pyproject.toml" in changed:
        p = subprocess.run([sys.executable, "-m", "pip", "install", "-e", str(REPO), "--quiet"],
                           capture_output=True, text=True, timeout=600, creationflags=NO_WINDOW)
        if p.returncode:
            return {"ok": False, "error": "se actualizó, pero falló pip install: " + p.stderr.strip()[-200:]}
    return {"ok": True, "changed": len(changed), **version()}
