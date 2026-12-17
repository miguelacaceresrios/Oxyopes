<p align="center"><img src="docs/banner.png" alt="Oxyopes" width="100%"></p>

**Capturas de página completa de tus proyectos web, en local y en segundos.** Eliges proyectos, le das a *Capturar* y aparecen en la galería, listas para copiar o compartir.

Todo corre en tu máquina con Chromium headless: sin cuentas, sin servicios externos, sin subir nada.

<p align="center"><img src="docs/interfaz.png" alt="Interfaz de Oxyopes" width="100%"></p>

## Instalar

Necesitas Python 3.11 o superior.

**Windows:** doble clic en `crear-acceso.bat`. Aparece **Oxyopes** en el Escritorio, y la primera vez que lo abras instala lo que falta.

**Cualquier sistema:**

```bash
pip install -e .
playwright install chromium
oxyopes
```

La interfaz se abre en su propia ventana (`http://127.0.0.1:4747`). En Windows corre sin consola y se apaga sola un par de minutos después de cerrar la ventana.

## Usar

1. Marca uno o más proyectos a la izquierda, o pega arriba una URL (no hace falta `https://`), una carpeta o un archivo `.html` de tu disco.
2. Elige los tamaños de pantalla: `desktop`, `tablet` y `mobile`.
3. Pulsa **Capturar**. Se capturan varias páginas a la vez y el botón muestra el avance; si pulsas de nuevo, se cancela.

En la galería:

- **Pasar el ratón** por una miniatura la recorre de arriba abajo.
- **Clic** la abre en el visor. Ahí te mueves con ← →, pulsas `F` para el tamaño real y `Ctrl+C` para copiarla.
- **Filtra** por proyecto, por tamaño o por texto (pulsa `/`).
- Cada captura trae botones para **copiar**, **abrir su carpeta** y **borrar**.
- **Tema claro u oscuro** y tamaño de miniaturas ajustable. La app recuerda lo que elegiste.

Pulsa `?` para ver todos los atajos.

## Actualizaciones

Si instalaste Oxyopes clonando el repo, se mantiene al día solo. Al abrirlo, y cada 30 minutos, revisa GitHub. Si hay mejoras, aparece un aviso verde arriba a la derecha con la lista de cambios; **Actualizar y reiniciar** baja la versión nueva, reinstala dependencias si cambiaron y recarga la ventana. Tus cambios locales, como tu `oxyopes.toml`, se guardan aparte y se vuelven a aplicar.

La galería también se actualiza en vivo: si aparecen o se borran capturas en la carpeta (desde la terminal, el explorador o una carpeta compartida), se refleja en segundos. La versión instalada se ve en la ayuda (`?`).

## Sin internet

Las carpetas y los archivos `.html` se sirven desde tu máquina, así que no necesitas red. Si no hay internet, Oxyopes lo detecta y corta al instante lo que viene de fuera (fuentes de Google, CDNs, analítica) para que la captura no se quede esperando. Las páginas salen con las fuentes del sistema en lugar de las web.

En `oxyopes.toml`, `dir` también acepta un archivo concreto: `dir = "../sitio/promo.html"`.

## Compartir

Selecciona capturas con `Ctrl+clic`, `Shift+clic` para un rango, `Ctrl+A` para todo lo visible o *seleccionar día*. Abajo aparece la barra de acciones:

| Acción | Qué entrega |
|---|---|
| **Copiar** | Una captura tal cual; si son varias, la hoja de contacto |
| **Hoja de contacto** | Un PNG con todas lado a lado |
| **ZIP** | Los archivos originales |
| **Página para compartir** | Un solo `.html` con galería y visor, que se abre sin servidor ni internet |

Los archivos van a Descargas.

## Configurar proyectos

Los proyectos se definen en `oxyopes.toml`. Cada uno usa **una** de tres formas de cargarse:

```toml
[projects.mi-sitio]          # sitio publicado
base = "https://ejemplo.com"
routes = ["/", "/precios"]

[projects.landing]           # carpeta con index.html; se sirve solo mientras captura
dir = "../landing"

[projects.app]               # comando que levanta el proyecto; se apaga al terminar
run = "npm run dev -- --port 5181 --strictPort"
cwd = "../app"
port = 5181
```

Si el puerto ya responde porque tienes el proyecto abierto, se usa tal cual. Las rutas relativas parten del `oxyopes.toml`.

Opciones por proyecto (o para todos en `[defaults]`):

| Clave | Para qué |
|---|---|
| `routes` | Rutas a capturar (por defecto `["/"]`) |
| `viewports` | Tamaños; puedes definir los tuyos en `[viewports]` |
| `delay` | Milisegundos extra antes de capturar |
| `hide` | Selectores CSS a ocultar (banners de cookies, chats) |
| `unfix` | Desfija headers `sticky`/`fixed` |
| `format` | `png` o `webp` |
| `ready_timeout` | Segundos de espera para que un `run` responda |

> **Equipo:** las rutas de `dir` y `cwd` dependen de dónde tenga cada quien sus carpetas. Ajusta tu `oxyopes.toml` local.

Las capturas se guardan en `capturas/<proyecto>/<fecha>/<ruta>@<tamaño>.png`.

## Terminal

```bash
oxyopes snap mi-sitio        # un proyecto
oxyopes snap --all           # todos
oxyopes url ejemplo.com --viewport mobile
oxyopes url ../sitio/index.html    # archivo local, sin red
oxyopes list
```

## Cómo captura

Carga la página y espera a que la red se calme, con un tope de unos segundos para sitios con polling. Si la respuesta es un error HTTP, lo marca como fallo. Después congela las animaciones, espera las fuentes, recorre la página para que carguen las imágenes diferidas y toma la captura completa.

Usa Python con Playwright y Pillow. La interfaz es un solo HTML, sin build.

## Licencia

MIT
