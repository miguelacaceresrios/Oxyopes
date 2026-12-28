from oxyopes.config import load


def test_una_carpeta_ausente_no_impide_usar_el_resto(tmp_path):
    cfg = tmp_path / "oxyopes.toml"
    cfg.write_text(
        '[projects.ok]\nbase = "https://example.com"\n'
        '[projects.dir]\ndir = "../no-existe"\n'
        '[projects.run]\nrun = "npm run dev"\ncwd = "../tampoco"\nport = 5000\n',
        encoding="utf-8",
    )
    c = load(cfg)
    assert list(c.projects) == ["ok"]
    assert set(c.missing) == {"dir", "run"}
