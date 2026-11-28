# claude-imagen-local

**Claude no sabe hacer imágenes. Esta skill le da un motor que corre en tu PC.**

Claude Code escribe el pedido para [ComfyUI](https://github.com/comfyanonymous/ComfyUI), ComfyUI hace la escena en tu tarjeta de video y un script pone encima el **texto exacto** y tu **logo real**. Tu material nunca sale de tu computadora.

![Post de ejemplo: fondo de ComfyUI + texto exacto](ejemplos/clinica.png)

## Por qué existe

Los generadores de imágenes dibujan las letras como dibujan una nube: con forma de letra, no como letra. A veces sale perfecto y a veces te escriben «EL ARCHIYO». Y si les das tu logo, lo pueden redibujar o cambiarle el color.

Aquí el trabajo se separa en dos:

| Qué | Quién lo hace | Por qué |
|---|---|---|
| La escena (la sala, la taza, el fondo) | ComfyUI + SDXL Lightning, en tu PC | Es lo que un generador hace bien |
| El texto y el logo | `montar.py`, con una fuente real y tu PNG | Una ñ siempre es una ñ; el logo no cambia |

Y ComfyUI **se prende solo cuando pides una imagen y se apaga apenas sale**, con prioridad baja, para que tu PC no se trabe mientras trabajas.

## Qué necesitas

- Windows 10/11 con una tarjeta **NVIDIA de 8 GB o más** (probado con una RTX 4070 Ti SUPER de 16 GB).
- [Claude Code](https://claude.com/claude-code).
- Python 3.10+ con Pillow: `pip install pillow`.
- Unos 15 GB libres en disco.

## Instalación (una sola vez)

1. **ComfyUI portable.** Baja el `.7z` para NVIDIA desde las [releases de ComfyUI](https://github.com/comfyanonymous/ComfyUI/releases) y descomprímelo, por ejemplo en `C:/ComfyUI/`. Te queda `C:/ComfyUI/ComfyUI_windows_portable/`.
2. **El modelo.** Baja `sdxl_lightning_4step.safetensors` (~7 GB) de [ByteDance/SDXL-Lightning](https://huggingface.co/ByteDance/SDXL-Lightning) y ponlo en `ComfyUI_windows_portable/ComfyUI/models/checkpoints/`. Licencia OpenRAIL++: permite uso comercial.
3. **La skill.** Copia la carpeta `.claude/skills/imagen-local/` de este repo a `.claude/skills/` de tu proyecto (o a `~/.claude/skills/` para tenerla en todos).
4. **Si ComfyUI no está en `C:/ComfyUI/ComfyUI_windows_portable`**, dile a la skill dónde está con una variable de entorno:
   ```
   setx COMFYUI_DIR "D:\ruta\a\ComfyUI_windows_portable"
   ```

No instales nodos de la comunidad (custom nodes) sin revisarlos: ya hubo nodos con malware. Esta skill no necesita ninguno.

## Cómo se usa

En Claude Code, pide la imagen como se la pedirías a una persona y agrega «usa /imagen-local»:

```
Crea una imagen cuadrada para un post de Instagram de una clínica dental en Lima llamada Clínica Dental Arcoíris. Una sala de consulta moderna y luminosa, sin personas. Arriba va este texto exacto: "Campaña navideña: atención dental sin miedo". Paleta blanca y celeste. Usa /imagen-local.
```

Claude separa la escena del texto, escribe el prompt en inglés para ComfyUI, mira el resultado, lo repite si no sirve y monta el texto y el logo. Al final verifica que ComfyUI quedó apagado.

En [PROMPT.md](PROMPT.md) están los 3 pedidos de la prueba del video (post, logo en una taza y miniatura de YouTube).

### Comandos directos (sin Claude)

```
python .claude/skills/imagen-local/scripts/imagen.py generar --prompt "modern bright dental clinic, white and light blue, no people, empty clean wall at the top" --formato cuadrado --out salida
python .claude/skills/imagen-local/scripts/montar.py --fondo salida/imagen-123.png --titulo "Campaña navideña:\natención dental sin miedo" --pie "Clínica Dental Arcoíris" --out post.png
python .claude/skills/imagen-local/scripts/imagen.py estado
python .claude/skills/imagen-local/scripts/imagen.py apagar
```

## Lo que no hace bien (honesto)

- Las escenas con mucho efecto (fuego, 3D, un logo integrado con la luz de un objeto) le salen mejor a ChatGPT o a Gemini.
- Un logo sobre un objeto oscuro va en una etiqueta: se respeta el logo, pero se nota pegado.
- A veces la escena sale otra cosa: se repite con otro prompt. Por eso se prueba con una imagen antes de pedir varias.

Sea cual sea la herramienta: **revisa el texto letra por letra antes de publicar.**

## Créditos

- [ComfyUI](https://github.com/comfyanonymous/ComfyUI) (GPL-3.0).
- [SDXL-Lightning](https://huggingface.co/ByteDance/SDXL-Lightning), de ByteDance (OpenRAIL++).

Hecho por **Arnold Torres**, ingeniero industrial y PMP, en [ARNAI LAB](https://www.arnailab.com/?utm_source=github&utm_campaign=imagen-local): implementamos IA en negocios. El video de la prueba, ChatGPT vs Gemini vs Claude con el mismo pedido: [Claude no sabe hacer imágenes. Le di ComfyUI.](https://youtu.be/lwv_-vtEYFk)

Licencia MIT.
