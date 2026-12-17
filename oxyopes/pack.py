"""Paquetes para compartir: hoja de contacto, ZIP y página HTML autocontenida."""
from __future__ import annotations

import base64
import html
import io
import zipfile
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BG = (20, 19, 15)
INK = (233, 227, 211)
DIM = (141, 134, 115)
LINE = (44, 42, 34)


def _font(size: int):
    for name in ("consola.ttf", "DejaVuSansMono.ttf", "Menlo.ttc"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def contact_sheet(files: list[Path], labels: list[str], col_w: int = 420,
                  max_h: int = 2600, gap: int = 28) -> bytes:
    """Una sola imagen con todas las capturas lado a lado, lista para pegar en un chat."""
    cols = min(len(files), 4)
    rows = (len(files) + cols - 1) // cols
    thumbs = []
    for f in files:
        with Image.open(f) as im:
            im = im.convert("RGB")
            h = round(im.height * col_w / im.width)
            im = im.resize((col_w, h), Image.LANCZOS)
            thumbs.append(im.crop((0, 0, col_w, min(h, max_h))))

    label_h, head = 30, 70
    row_h = [max(t.height for t in thumbs[r * cols:(r + 1) * cols]) for r in range(rows)]
    W = gap + cols * (col_w + gap)
    H = head + sum(rh + label_h + gap for rh in row_h) + gap
    sheet = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(sheet)
    d.text((gap, 24), "Oxyopes", fill=INK, font=_font(22))
    d.text((gap + 130, 30), datetime.now().strftime("%Y-%m-%d %H:%M"), fill=DIM, font=_font(14))

    y = head
    for r in range(rows):
        for c in range(cols):
            i = r * cols + c
            if i >= len(thumbs):
                break
            x = gap + c * (col_w + gap)
            d.text((x, y), labels[i][:52], fill=DIM, font=_font(14))
            sheet.paste(thumbs[i], (x, y + label_h))
            d.rectangle((x - 1, y + label_h - 1, x + col_w, y + label_h + thumbs[i].height),
                        outline=LINE)
        y += row_h[r] + label_h + gap

    buf = io.BytesIO()
    sheet.save(buf, "PNG")
    return buf.getvalue()


def zip_pack(files: list[Path], names: list[str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:  # imágenes ya vienen comprimidas
        for f, n in zip(files, names):
            z.write(f, n)
    return buf.getvalue()


def _webp_b64(f: Path) -> str:
    with Image.open(f) as im:
        buf = io.BytesIO()
        im.convert("RGB").save(buf, "WEBP", quality=84, method=4)
    return base64.b64encode(buf.getvalue()).decode()


def html_pack(files: list[Path], labels: list[str], title: str) -> bytes:
    """Un solo .html con todo embebido: se abre con doble clic, sin servidor ni internet."""
    items = "".join(
        f'<figure data-i="{i}"><div class="t"><img src="data:image/webp;base64,{_webp_b64(f)}" '
        f'alt="{html.escape(l)}"></div><figcaption>{html.escape(l)}</figcaption></figure>'
        for i, (f, l) in enumerate(zip(files, labels)))
    t = html.escape(title)
    page = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{t}</title><style>
*{{box-sizing:border-box;margin:0}}body{{background:#14130f;color:#e9e3d3;font:14px/1.4 ui-monospace,Consolas,monospace;padding:36px 40px 80px}}
h1{{font:italic 600 30px Georgia,serif}}p.s{{color:#8d8673;margin:6px 0 30px;font-size:12px;letter-spacing:.1em;text-transform:uppercase}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:24px}}
figure{{cursor:zoom-in}}.t{{aspect-ratio:4/5;overflow:hidden;border:1px solid #2c2a22;background:#1b1a15}}
.t img{{width:100%;display:block;transition:transform 3s ease-in-out}}figure:hover .t img{{transform:translateY(calc(-100% + 320px))}}
figcaption{{font-size:12px;padding-top:7px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
#v{{position:fixed;inset:0;background:rgba(10,9,7,.95);display:none;overflow:auto;cursor:zoom-out}}#v.o{{display:block}}
#v img{{display:block;max-width:min(1440px,94vw);margin:56px auto 40px}}#v b{{position:fixed;top:0;left:0;right:0;padding:12px 24px;background:#14130f;border-bottom:1px solid #2c2a22;font-weight:400;font-size:12px}}
#v b span{{color:#8d8673;float:right}}</style></head><body>
<h1>{t}</h1><p class="s">{len(files)} capturas · {datetime.now():%Y-%m-%d}</p><main>{items}</main>
<div id="v"><b><em id="vc"></em><span>← → navegar · Esc cerrar</span></b><img id="vi" alt=""></div>
<script>
const F=[...document.querySelectorAll('figure')],v=document.getElementById('v');let k=0;
function show(i){{k=(i+F.length)%F.length;const f=F[k];document.getElementById('vi').src=f.querySelector('img').src;
document.getElementById('vc').textContent=f.querySelector('figcaption').textContent;v.classList.add('o');v.scrollTop=0}}
F.forEach((f,i)=>f.onclick=()=>show(i));v.onclick=()=>v.classList.remove('o');
addEventListener('keydown',e=>{{if(!v.classList.contains('o'))return;if(e.key==='Escape')v.classList.remove('o');
if(e.key==='ArrowRight')show(k+1);if(e.key==='ArrowLeft')show(k-1)}});
</script></body></html>"""
    return page.encode("utf-8")
