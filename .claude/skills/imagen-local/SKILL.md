---
name: imagen-local
description: Genera imágenes con ComfyUI en la PC del usuario (SDXL Lightning), prendiéndolo SOLO para esa tanda con prioridad baja y apagándolo siempre al terminar; después pone encima el texto exacto y el logo real con montar.py. Usar cuando el usuario diga /imagen-local, «hazme una imagen», «genera una imagen», «un post para Instagram», «una miniatura», «pon mi logo en…», «¿ComfyUI está prendido?», «apaga ComfyUI» o «la PC está lenta».
---

# /imagen-local — Claude hace imágenes en tu PC, sin trabarla

Claude no genera imágenes. Esta skill le da un motor: ComfyUI en tu computadora. Claude escribe el pedido para el generador, ComfyUI hace el fondo y `montar.py` pone encima el texto y el logo de verdad. Tu material no sale de tu PC.

## Reglas
1. **ComfyUI se prende solo cuando el usuario pide una imagen**, y se apaga apenas sale. Nunca dejarlo prendido.
2. **Siempre a través de `scripts/imagen.py`.** Nunca abrir `main.py` a mano.
3. **Primero con `--n 1`.** Si gusta, se repite con la misma `--seed` o se piden más variantes.
4. **Al terminar, `imagen.py estado` tiene que decir «Apagado».** Si no, `imagen.py apagar`.
5. **Modelos de 8 GB o menos** (SDXL Lightning pesa ~7 GB). Los modelos grandes llenan la memoria y congelan la PC.
6. **Nada de nodos de la comunidad (custom nodes) sin revisarlos:** ya hubo nodos con malware.

## Cómo trabajar un pedido
1. **Separar el pedido en dos partes:** la escena (va al generador) y lo exacto (texto, logo, nombre del negocio: va a `montar.py`).
2. **Escribir el prompt del generador en inglés, corto (menos de 55 palabras), solo la escena.** Nada de texto, letras, logos ni caras: salen deformes. Si después va texto encima, pedir espacio libre: «empty clean wall at the top», «empty dark space on the left».
3. Generar:
   ```
   python .claude/skills/imagen-local/scripts/imagen.py generar --prompt "<escena en inglés>" --formato cuadrado|horizontal|vertical --out <carpeta> --prefijo <nombre>
   ```
4. **Mirar la imagen antes de seguir.** Si la escena no sirve (salió otra cosa, una persona, un objeto deforme), cambiar el prompt y repetir. Contar los intentos.
5. Montar lo exacto:
   ```
   python .claude/skills/imagen-local/scripts/montar.py --fondo <imagen> --titulo "<texto exacto>" [--pie "<negocio>"] [--logo <png>] [--etiqueta] --out <final.png>
   ```
   - Fondo claro: título azul oscuro con `--banda blanca` (por defecto). Fondo oscuro: `--color "#FFFFFF" --banda oscura`.
   - Un logo sobre un objeto oscuro (taza negra, polo negro): `--etiqueta`, para no cambiar sus colores.
6. Mostrar el resultado al usuario y revisar letra por letra antes de decir «listo».

## Comandos
```
python .claude/skills/imagen-local/scripts/imagen.py estado
python .claude/skills/imagen-local/scripts/imagen.py apagar
```
- Arrancar el servidor tarda de 15 a 45 s; cada imagen, de 2 a 10 s según la tarjeta.
- Cada carpeta de salida guarda `imagenes.json` con el prompt, la semilla y el tiempo de cada imagen.
- Configuración con variables de entorno: `COMFYUI_DIR` (carpeta de ComfyUI portable), `COMFYUI_SALIDA`, `COMFYUI_MODELO`.

## Cuándo usar otra herramienta
ChatGPT o Gemini integran mejor un objeto dentro de una escena con mucho efecto (luz, 3D, fuego). Esta skill gana cuando hay texto exacto, un logo real o material que no quieres subir a ningún servidor. Sea cual sea la herramienta: revisar el texto letra por letra antes de publicar.
