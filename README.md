# Oxyopes
 
> Capturas de página completa de tus proyectos web, en lote y en local. Sin servicios externos y sin tokens.
 
*Oxyopes* es el género de las arañas lince, que cazan con la vista en lugar de con telaraña. Esta herramienta funciona parecido: abre cada página, espera a que cargue por completo y la captura.
 
---
 
## Qué hace
 
- Captura **páginas completas** (`full_page`), no solo lo que se ve en pantalla.
- Procesa **todos los proyectos de una vez** a partir de un archivo de configuración.
- Captura **varios viewports** por ruta (desktop, tablet y móvil).
- Hace **scroll progresivo** para que se carguen las imágenes con lazy-load.
- **Congela animaciones y transiciones** y espera a que carguen las fuentes, para evitar capturas a medio fade.
- **Desfija headers sticky y fixed** para que no se repitan ni tapen contenido.
- **Oculta elementos** por selector, como cookie banners, chats o popups.
- Exporta a **PNG** o **WebP** con una estructura de carpetas predecible.
 
## Stack
 
| Pieza     | Elección                     |
|-----------|------------------------------|
| Lenguaje  | Python 3.11+                 |
| Motor     | Playwright (Chromium headless) |
| Config    | TOML                         |
| CLI       | Typer                        |
| Imagen    | Pillow (conversión a WebP)   |
 
Funciona en Windows, Linux y NixOS.
 
## Instalación
 
```bash
git clone https://github.com/<usuario>/oxyopes
cd oxyopes
pip install -e .
playwright install chromium
```
 
## Uso
 
```bash
oxyopes snap shan-ghai          # un proyecto
oxyopes snap --all              # todos los proyectos del config
oxyopes url https://ejemplo.com --mobile   # captura suelta
oxyopes list                    # proyectos configurados
```
 
Opciones comunes:
 
| Flag             | Descripción                               |
|------------------|-------------------------------------------|
| `--viewport`     | `desktop`, `tablet`, `mobile` o `WxH`     |
| `--format`       | `png` (por defecto) o `webp`              |
| `--out`          | carpeta de salida (por defecto `capturas/`) |
| `--delay`        | ms extra de espera antes de capturar      |
| `--headed`       | abre el navegador visible para depurar    |
 
## Configuración
 
`oxyopes.toml`:
 
```toml
[defaults]
viewports = ["desktop", "mobile"]
format = "png"
delay = 500
hide = [".cookie-banner", "#chat-widget"]
 
[viewports]
desktop = [1440, 900]
tablet  = [834, 1112]
mobile  = [390, 844]
 
[projects.shan-ghai]
base = "https://shangaiwok.com"
routes = ["/", "/menu", "/pedidos"]
 
[projects.remo]
base = "http://localhost:5173"
routes = ["/", "/miembros", "/ingresos"]
viewports = ["desktop"]
delay = 1500
unfix = true
```
 
## Salida
 
```
capturas/
└── shan-ghai/
    └── 2026-12-17/
        ├── index@desktop.png
        ├── index@mobile.png
        ├── menu@desktop.png
        └── menu@mobile.png
```
 
## Cómo captura cada página
 
1. Abre la ruta y espera a `networkidle`.
2. Inyecta CSS que pone animaciones y transiciones en `0s`.
3. Espera a `document.fonts.ready`.
4. Hace scroll hasta el final por tramos para disparar el lazy-load y luego vuelve arriba.
5. Oculta los selectores de `hide` y, si está activado `unfix`, desfija los elementos `fixed`/`sticky`.
6. Aplica el `delay` configurado y captura.
 
## Roadmap
 
- [ ] Núcleo CLI (`snap`, `url`, `list`)
- [ ] Ejecución en paralelo por proyecto
- [ ] Modo `diff`: comparación visual contra la captura anterior
- [ ] Mockups en marco de dispositivo para portafolio
- [ ] Hook post-push (integración con Apus)
- [ ] GUI ligera lanzable desde Arca
 
## Licencia
 
MIT
 
