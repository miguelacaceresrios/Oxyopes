"""El servidor local solo debe obedecer a su propia interfaz."""
import http.client
import json
import threading
from http.server import ThreadingHTTPServer

import pytest

from oxyopes.server import State, make_handler


@pytest.fixture
def app(tmp_path):
    home = tmp_path / "oxyopes"
    shot = home / "capturas" / "web" / "2026-01-01" / "index@desktop.png"
    shot.parent.mkdir(parents=True)
    shot.write_bytes(b"png")
    cfg = home / "oxyopes.toml"
    cfg.write_text('[projects.web]\nbase = "https://example.com"\n', encoding="utf-8")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(State(str(cfg))))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_port, shot
    srv.shutdown()
    srv.server_close()


def call(port, method, path, body=None, **headers):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    c.request(method, path, json.dumps(body) if body is not None else None,
              {k.capitalize(): v for k, v in headers.items()})
    r = c.getresponse()
    data = r.read()
    c.close()
    return r.status, data


DELETE = {"files": ["web/2026-01-01/index@desktop.png"]}


def test_la_interfaz_funciona(app):
    port, shot = app
    assert call(port, "GET", "/")[0] == 200
    assert len(json.loads(call(port, "GET", "/api/gallery")[1])) == 1
    status, _ = call(port, "POST", "/api/delete", DELETE, origin=f"http://127.0.0.1:{port}")
    assert status == 200
    assert not shot.exists()


@pytest.mark.parametrize("origin", ["https://malo.example", "null", "http://127.0.0.1:1"])
def test_otra_pagina_no_puede_borrar(app, origin):
    port, shot = app
    assert call(port, "POST", "/api/delete", DELETE, origin=origin)[0] == 403
    assert shot.exists()


def test_dns_rebinding_no_lee_nada(app):
    port, _ = app
    assert call(port, "GET", "/api/gallery", host=f"malo.example:{port}")[0] == 403


def test_no_se_sale_de_la_carpeta_de_capturas(app):
    port, _ = app
    assert call(port, "GET", "/shots/..%2Foxyopes.toml")[0] == 404
