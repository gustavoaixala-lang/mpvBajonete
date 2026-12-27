# mpvBajonete

**Hice mpvBajonete porque compartir URLs de YouTube con mpv no siempre
funciona bien.** La aplicación crea lanzadores para reproducir vídeos o listas
de YouTube con las opciones correctas, desde el menú de aplicaciones o la
bandeja del sistema.

![Ventana principal de mpvBajonete](docs/mpvbajonete-window.png)

En vez de abrir YouTube en el navegador y copiar una URL en la terminal,
mpvBajonete permite guardar un lanzador con nombre propio, formato de
reproducción y ubicación personal. Cada lanzador puede abrirse, pausarse,
controlar el volumen y gestionar listas desde el icono de la bandeja.

## Instalar el paquete

Descarga el paquete
[`mpvbajonete_1.0.3_all.deb` desde la versión 1.0.3](https://github.com/gustavoaixala-lang/mpvBajonete/releases/tag/v1.0.3)
o compila e instala desde este repositorio.

Desde la carpeta que contiene el archivo `.deb`, ejecuta:

```sh
sudo apt install ./mpvbajonete_1.0.3_all.deb
```

`apt` resolverá e instalará las dependencias declaradas por el paquete:
Python 3, GTK 3 para Python (`python3-gi` y `gir1.2-gtk-3.0`), `mpv` y `yt-dlp`.

El lanzador gráfico aparecerá en el menú de aplicaciones como
**mpvBajonete**.

## Uso

- `mpvBajonete`: abre la ventana del generador.
- `mpvBajonete --help`: muestra la ayuda de la línea de comandos.
- `mpvBajonete --version`: muestra la versión instalada.
- **Administrar lanzadores**: regenera o elimina lanzadores registrados después
  de confirmar la acción.

La aplicación acepta enlaces de videos o listas de reproducción de YouTube.
Los accesos nuevos se crean como
`mpvBajonete-<nombre-normalizado>.desktop` y usan el prefijo
`mpvBajonete - ` en su nombre visible.

Los valores iniciales son `~/.local/bin/` y la carpeta Escritorio definida por
XDG (`~/Desktop/` si no existe una configuración). Las preferencias se guardan
en `~/.config/mpvBajonete/settings.json`. Los lanzadores creados no se eliminan
al desinstalar el generador.

Para quitar la aplicación:

```sh
sudo apt remove mpvbajonete
```
