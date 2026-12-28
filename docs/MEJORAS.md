# Rediseño de Oxyopes · tier list de mejoras

> **Actualización, 27 dic 2026:** la parte visual de esta lista (vidrio, cielo, perlas, dock flotante) se reemplazó por una interfaz neutra para uso prolongado. Las funciones siguen igual.

Todas aplicadas en `oxyopes/ui/index.html`.

## S · cambian cómo se siente la app
1. Cabecera convertida en una sola barra de vidrio flotante, en vez de piezas sueltas sobre el cielo.
2. Tokens de diseño unificados: radios (10/14/20/28), espaciado y tres niveles de sombra.
3. Escala tipográfica consistente (11/12/13/14/16/22/30).
4. Fuera las capas fantasma y los destellos que ensuciaban los paneles.
5. Tarjetas más limpias: barra de ventana fina, miniatura protagonista, datos en dos líneas claras.
6. Botón Capturar con icono de obturador y el progreso dibujado dentro del propio botón.
7. Miniaturas con brillo de carga (esqueleto) mientras llegan.
8. Proyectos: casilla integrada en el icono de vidrio; la fila entera es el objetivo.
9. Texto legible sobre el vidrio: tinta azul oscura y vidrio más opaco donde hay lectura.
10. Anillo de foco visible y coherente para usar todo con teclado.
11. Barra de selección convertida en un dock centrado con iconos.
12. Avisos con icono, botón para cerrar y una barra que marca cuánto les queda.
13. Visor con fondo a cuadros sutil y la ventana a todo el alto disponible.
14. Galería vacía con tres pasos claros para empezar.
15. Filtros agrupados en un único control segmentado de vidrio.
16. Hover de tarjeta suave: elevación con resorte, sin saltos.
17. Curvas de animación comunes para todo y respeto a "reducir movimiento".
18. Escena de fondo más tranquila: menos piezas en movimiento y más profundidad.
19. Marca de "nueva" como perla verde brillante en la esquina.
20. Tema noche afinado con los mismos tokens que el de día.

## A · trabajar más rápido
1. Buscador con la tecla `/` indicada dentro del campo.
2. Botón para vaciar cada buscador.
3. Contador de proyectos marcados junto al título.
4. Encabezado de día fijo arriba al desplazarse.
5. Ejemplo dentro del campo de URL.
6. Filtros recordados entre sesiones (proyecto, tamaño y búsqueda).
7. Doble clic en un proyecto: marcar solo ese.
8. Porcentaje visible en la cápsula de captura.
9. Hora relativa en las tarjetas ("hace 3 min").
10. Inicio/Fin en el visor para ir a la primera o la última.
11. Botón flotante para volver arriba de la galería.
12. Confirmación de borrado con icono y Esc / Enter claros.
13. Ayuda reordenada en secciones (galería, visor, selección).
14. Cuántas capturas tiene cada proyecto, en su fila.
15. Hora en cada línea de la actividad.
16. Actividad vacía con un mensaje amable.
17. Conteo en cada chip de tamaño.
18. Avisos que se cierran con clic.
19. Esc cierra también el aviso de versión nueva.
20. Tarjetas enfocables con Tab; Enter abre, Espacio selecciona.

## B · pulido visual
1. Barras de desplazamiento de vidrio finas.
2. Selección de texto con el azul de la marca.
3. Iconos con trazo uniforme.
4. Icono nuevo de obturador para capturar.
5. Separadores con degradado en vez de líneas duras.
6. Deslizador de tamaño entre un icono pequeño y uno grande.
7. Selector de proyecto con flecha propia.
8. Casillas redondas con check animado.
9. Insignia de dispositivo sobre la miniatura.
10. Sombra interior en la miniatura para dar profundidad.
11. Alto de la página como cápsula tenue siempre visible.
12. Logotipo con el icono real de la app.
13. Puntos del lema que laten mientras captura.
14. Cursor de lupa solo sobre la miniatura.
15. Números de la tira del visor.
16. Modales con el fondo desenfocado.
17. Aviso de versión con flecha hacia su botón.
18. Hover en las filas de la actividad.
19. Cifras tabulares (no bailan al cambiar).
20. Etiquetas de día en cápsula con número aparte.

## C · detalles, accesibilidad y rendimiento
1. `content-visibility` en las tarjetas para galerías grandes.
2. Nombres accesibles en todos los botones de solo icono.
3. `role="dialog"` y `aria-modal` en los diálogos.
4. Con "reducir movimiento" se apaga la escena animada.
5. Las animaciones de fondo se pausan si la ventana no se ve.
6. Menos desenfoque en piezas pequeñas (más fluido).
7. `will-change` solo durante el hover.
8. El título de la ventana muestra el progreso: "(3/10) Oxyopes".
9. El título vuelve a la normalidad al terminar.
10. Tema y filtros recordados.
11. Miniaturas lejanas con prioridad baja de carga.
12. Barra lateral más angosta en pantallas pequeñas.
13. Barra de herramientas que se adapta al ancho.
14. Soporte básico de alto contraste de Windows.
15. Texto alternativo en las miniaturas.
16. Textos y tooltips en español consistente.
17. Botón cerrar de los avisos accesible.
18. `color-scheme` declarado para controles nativos.
19. Límite de burbujas a la vez.
20. Objetivos clicables de al menos 32 px.
