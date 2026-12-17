# Oxyopes

**Capturas de página completa de tus proyectos web, desde una ventana tranquila y en local.**

*Oxyopes* es el género de las arañas lince, que no tejen telaraña: cazan con la vista. Esta herramienta hace lo mismo con tus proyectos. Abre cada página, espera a que cargue por completo y la captura de arriba a abajo.

Todo corre en tu máquina con un Chromium headless. No usa servicios externos ni cuentas, no gasta tokens y no sube nada.

---

## Arrancar

```bash
pip install -e .
playwright install chromium
```

En Windows: doble clic en **`crear-acceso.bat`** una vez y aparece **Oxyopes** con su ícono en el Escritorio. La primera vez que lo abras instala lo que falta. Se abre en su propia ventana (Edge o Chrome en modo app). En cualquier sistema también puedes usar:

```bash
oxyopes
```

Se abre la interfaz en `http://127.0.0.1:4747`. Ahí eliges uno o varios proyectos, marcas los viewports y le das a **Capturar**. Las capturas aparecen en la galería a medida que salen, agrupadas por día. Al pasar el mouse por encima, la miniatura recorre la página. Con un clic se abre en grande.

Si solo quieres una página suelta, escribe la URL en la barra de arriba y presiona Enter.

## Mostrar y compartir

La idea es que nadie tenga que abrir cinco pestañas para ver cómo va un diseño.

- **Copiar:** cada captura tiene su botón *copiar*. También puedes usar `Ctrl+C` en el visor. La imagen va directo al portapapeles, lista para pegar en Discord, WhatsApp o Figma.
- **Seleccionar:** usa el cuadro de la esquina de cada miniatura, haz `Ctrl`/`Shift`+clic, o pulsa *seleccionar día* para tomar todo un día. Abajo aparece la barra de paquete con estas opciones:

| Acción                    | Qué entrega                                                                 |
|---------------------------|-----------------------------------------------------------------------------|
| **Copiar**                | Con una seleccionada, la copia tal cual. Con varias, copia la hoja de contacto |
| **Hoja de contacto**      | Un solo PNG con todas las capturas lado a lado y su nombre                  |
| **Página para compartir** | Un solo `.html` con todo adentro. Se abre con doble clic, sin servidor ni internet, y trae galería, visor y navegación con ← → |
| **ZIP**                   | Las capturas originales, con su estructura de carpetas                      |

El título del paquete sale del proyecto y se puede editar. Los archivos quedan en Descargas.

## Tus proyectos

Se definen en `oxyopes.toml`, uno por bloque:

```toml
[projects.shan-ghai]
base = "https://shangaiwok.com"
routes = ["/", "/menu", "/pedidos"]
hide = [".cookie-banner"]

[projects.remo]
base = "http://localhost:5173"
routes = ["/", "/miembros"]
viewports = ["desktop"]
delay = 1500
unfix = true
```

Cada proyecto se carga de una de tres formas:

| Modo   | Para qué                                                                     |
|--------|------------------------------------------------------------------------------|
| `base` | Un sitio ya publicado                                                        |
| `dir`  | Una carpeta con `index.html`; se sirve en un puerto libre solo mientras captura |
| `run`  | Un comando (`npm run dev`, `go run ...`) con su `cwd` y `port`. Lo levanta, espera a que responda, captura y lo apaga con todos sus procesos hijos |

Si el puerto ya responde porque tienes el proyecto abierto, lo usa tal cual y no lo toca. La salida del comando queda en `capturas/_logs/<proyecto>.log`.

| Clave       | Qué hace                                                       |
|-------------|----------------------------------------------------------------|
| `ready_timeout` | Segundos de espera para que el comando responda (por defecto 120) |
| `routes`    | Rutas a capturar                                               |
| `viewports` | `desktop`, `tablet`, `mobile` o los que definas en `[viewports]` |
| `delay`     | Milisegundos extra antes de capturar, útil para SPAs lentas    |
| `hide`      | Selectores CSS que se ocultan: banners, chats, popups          |
| `unfix`     | Desfija headers `sticky`/`fixed` para que no tapen contenido    |
| `format`    | `png` o `webp`                                                 |

Lo que va en `[defaults]` aplica a todos los proyectos.

## Dónde quedan

```
capturas/
├── shan-ghai/
│   └── 2026-12-17/
│       ├── index@desktop.png
│       ├── index@mobile.png
│       └── menu@desktop.png
└── _sueltas/
    └── 2026-12-17/
        └── example-com@desktop.png
```

## Qué hace antes de cada captura

1. Carga la página y espera a que la red quede quieta. Si nunca se calma, por polling o websockets, se conforma con el evento `load`.
2. Si la respuesta es 4xx o 5xx, la marca como error en lugar de guardar una captura de la página de error.
3. Congela animaciones y transiciones para que no salgan frames a medio fade.
4. Espera a que carguen las fuentes.
5. Recorre la página hacia abajo para que se carguen las imágenes con lazy-load y vuelve arriba.
6. Oculta lo que pediste en `hide` y, con `unfix`, desfija los headers.
7. Captura la página completa.

## Desde la terminal

La interfaz es lo principal, pero los mismos pasos funcionan en scripts:

```bash
oxyopes snap shan-ghai     # un proyecto
oxyopes snap --all         # todos
oxyopes url https://example.com --viewport mobile
oxyopes list
```

## Stack

Python 3.11+, Playwright (Chromium) y Pillow, que se usa para la hoja de contacto y el WebP. La interfaz es un solo HTML servido por la librería estándar, sin frameworks ni build.

## Lo que sigue

- [ ] Modo diff: resaltar qué cambió respecto a la captura anterior
- [ ] Mockups en marco de dispositivo para portafolio
- [ ] Captura automática después de cada push desde Apus
- [ ] Lanzarlo desde Arca

## Licencia

MIT
