# mpvBajonete

Generador gráfico de lanzadores independientes de YouTube para mpv. Al cerrar
la ventana del reproductor, este queda disponible en la bandeja del sistema.

## Instalar el paquete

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
