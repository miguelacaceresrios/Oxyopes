"""Motor de captura: Playwright + Chromium headless."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Callable

from playwright.async_api import TimeoutError as PWTimeout
from playwright.async_api import async_playwright

from .config import Config, Project
from .local import running

FREEZE_CSS = """
*, *::before, *::after {
  animation-duration: 0s !important;
  animation-delay: 0s !important;
  transition: none !important;
  caret-color: transparent !important;
  scroll-behavior: auto !important;
}
"""

AUTOSCROLL_JS = """
async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const step = Math.max(200, Math.floor(window.innerHeight * 0.8));
  for (let i = 0; i < 80; i++) {
    const before = window.scrollY;
    window.scrollBy(0, step);
    await sleep(120);
    if (window.scrollY === before) break;
  }
  window.scrollTo(0, 0);
  await sleep(150);
}
"""

UNFIX_JS = """
() => {
  for (const el of document.querySelectorAll('body *')) {
    const pos = getComputedStyle(el).position;
    if (pos === 'fixed') el.style.setProperty('position', 'absolute', 'important');
    else if (pos === 'sticky') el.style.setProperty('position', 'static', 'important');
  }
}
"""

Progress = Callable[[dict], None]


@dataclass
class Shot:
    project: str
    route: str
    viewport: str
    file: Path | None
    error: str | None = None


def route_slug(route: str) -> str:
    s = route.strip("/").split("?")[0].split("#")[0]
    s = re.sub(r"[^a-zA-Z0-9_-]+", "-", s).strip("-")
    return s or "index"


async def _shoot(browser, url: str, size: tuple[int, int], dest: Path, delay: int,
                 hide: list[str], unfix: bool, fmt: str) -> None:
    ctx = await browser.new_context(viewport={"width": size[0], "height": size[1]},
                                    device_scale_factor=1, reduced_motion="reduce")
    page = await ctx.new_page()
    try:
        try:
            resp = await page.goto(url, wait_until="networkidle", timeout=45_000)
        except PWTimeout:
            # Páginas con polling o websockets nunca llegan a networkidle
            resp = await page.goto(url, wait_until="load", timeout=45_000)
        if resp is not None and resp.status >= 400:
            raise RuntimeError(f"HTTP {resp.status}")

        await page.add_style_tag(content=FREEZE_CSS)
        if hide:
            await page.add_style_tag(
                content=",".join(hide) + "{display:none !important;}")
        await page.evaluate("document.fonts.ready")
        await page.evaluate(AUTOSCROLL_JS)
        if unfix:
            await page.evaluate(UNFIX_JS)
        if delay > 0:
            await page.wait_for_timeout(delay)

        dest.parent.mkdir(parents=True, exist_ok=True)
        png = dest.with_suffix(".png")
        await page.screenshot(path=str(png), full_page=True, animations="disabled")
        if fmt == "webp":
            from PIL import Image
            with Image.open(png) as im:
                im.save(dest.with_suffix(".webp"), "WEBP", quality=88, method=4)
            png.unlink()
    finally:
        await ctx.close()


async def snap_project(cfg: Config, project: Project, on: Progress = lambda e: None) -> list[Shot]:
    day = date.today().isoformat()
    jobs = [(r, vp) for r in project.routes for vp in project.viewports]
    if project.run:
        on({"type": "boot", "project": project.name, "detail": project.run})
    with running(project, cfg.out / "_logs") as base:
        return await _snap_routes(cfg, project, base, day, jobs, on)


async def _snap_routes(cfg, project, base, day, jobs, on) -> list[Shot]:
    shots: list[Shot] = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            for i, (route, vp) in enumerate(jobs, 1):
                url = base + (route if route.startswith("/") else "/" + route)
                dest = cfg.out / project.name / day / f"{route_slug(route)}@{vp}.{project.format}"
                on({"type": "start", "project": project.name, "route": route,
                    "viewport": vp, "i": i, "n": len(jobs)})
                try:
                    await _shoot(browser, url, cfg.viewports[vp], dest, project.delay,
                                 project.hide, project.unfix, project.format)
                    shot = Shot(project.name, route, vp, dest)
                except Exception as e:  # noqa: BLE001 — se reporta y se sigue
                    shot = Shot(project.name, route, vp, None, str(e).splitlines()[0])
                shots.append(shot)
                on({"type": "done", "project": project.name, "route": route, "viewport": vp,
                    "i": i, "n": len(jobs),
                    "file": str(shot.file.relative_to(cfg.out)).replace("\\", "/") if shot.file else None,
                    "error": shot.error})
        finally:
            await browser.close()
    return shots


async def snap_url(url: str, out: Path, size: tuple[int, int], vp_name: str,
                   fmt: str = "png", delay: int = 500) -> Path:
    from urllib.parse import urlparse
    u = urlparse(url)
    dest = out / "_sueltas" / date.today().isoformat() / \
        f"{route_slug(u.netloc + u.path)}@{vp_name}.{fmt}"
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        try:
            await _shoot(browser, url, size, dest, delay, [], False, fmt)
        finally:
            await browser.close()
    return dest
