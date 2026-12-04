# Plugins de BRO-Downloads

Esta carpeta contiene los **plugins oficiales** incluidos con la aplicación (mostrados con origen `"Oficial"`).
Los plugins instalados manualmente por el usuario se ubican en `~/.brodownloads/plugins/`.

Cada plugin es una subcarpeta con un manifiesto `plugin.json`:

```json
{
  "id": "ejemplo-sitio",
  "name": "Ejemplo Sitio",
  "version": "1.0.0",
  "author": "TuNombre",
  "domains": ["ejemplo.com", "cdn.ejemplo.com"],
  "github_url": "https://github.com/usuario/bro-plugin-ejemplo",
  "description": "Descripción breve de qué resuelve este plugin.",
  "settings": [
    {
      "key": "quality",
      "label": "Calidad preferida",
      "type": "select",
      "options": ["1080p", "720p", "480p"],
      "default": "1080p"
    },
    {
      "key": "embed_subtitles",
      "label": "Embeber subtítulos con FFmpeg",
      "type": "bool",
      "default": true
    }
  ]
}
```
