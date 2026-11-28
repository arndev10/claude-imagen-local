"""Pone texto EXACTO y tu logo REAL encima de una imagen (por ejemplo, un fondo hecho con imagen.py).

El generador dibuja letras como dibuja nubes: con forma de letra, pero no siempre la letra correcta.
Este script escribe el texto con una fuente de verdad y pega el logo sin redibujarlo, así que una ñ
siempre es una ñ y tu logo nunca cambia de color.

  python montar.py --fondo fondo.png --titulo "Campaña navideña: atención dental sin miedo" --out post.png
  python montar.py --fondo fondo.png --titulo "EL ARCHIVO MENTÍA" --logo excel.png --logo claude.png --out mini.png
  python montar.py --fondo taza.png --logo mi-logo.png --etiqueta --out taza-con-logo.png

Opciones:
  --titulo      texto grande arriba (usa \\n para partir la línea)
  --pie         texto chico abajo, en una pastilla (p. ej. el nombre del negocio)
  --logo        uno o varios PNG con fondo transparente; van arriba a la derecha, o al centro con --etiqueta
  --etiqueta    pone el (primer) logo al centro sobre una etiqueta blanca (útil sobre objetos oscuros)
  --color       color del título (por defecto azul oscuro #0B3A66; en fondos oscuros usa #FFFFFF)
  --banda       blanca | oscura | ninguna: degradado detrás del título para que se lea (por defecto blanca)
  --fuente      archivo .ttf/.otf; por defecto busca Montserrat ExtraBold, luego Arial Bold

Requiere: pip install pillow
"""
import argparse, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FUENTES = ["Montserrat-ExtraBold.ttf", "C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def fuente(ruta, tam):
    for f in ([ruta] if ruta else []) + FUENTES:
        try:
            return ImageFont.truetype(f, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def ajustar(draw, texto, ruta_fuente, ancho_max, tam):
    """Baja el tamaño hasta que cada línea entre en ancho_max."""
    while tam > 16:
        f = fuente(ruta_fuente, tam)
        if all(draw.textlength(l, font=f) <= ancho_max for l in texto.split("\n")):
            return f
        tam -= 4
    return fuente(ruta_fuente, tam)


def banda(im, alto, oscura):
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    c = (10, 15, 30) if oscura else (255, 255, 255)
    for y in range(alto):
        a = 235 if y < alto * 0.7 else int(235 * (1 - (y - alto * 0.7) / (alto * 0.3)))
        d.line([(0, y), (im.width, y)], fill=(*c, a))
    return Image.alpha_composite(im, capa)


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fondo", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--titulo")
    ap.add_argument("--pie")
    ap.add_argument("--logo", action="append", default=[])
    ap.add_argument("--etiqueta", action="store_true")
    ap.add_argument("--color", default="#0B3A66")
    ap.add_argument("--banda", choices=["blanca", "oscura", "ninguna"], default="blanca")
    ap.add_argument("--fuente")
    a = ap.parse_args()

    im = Image.open(a.fondo).convert("RGBA")
    W, H = im.size
    m = int(W * 0.05)

    if a.titulo:
        texto = a.titulo.replace("\\n", "\n")
        if a.banda != "ninguna":
            im = banda(im, int(H * 0.3), a.banda == "oscura")
        d = ImageDraw.Draw(im)
        f = ajustar(d, texto, a.fuente, W - 2 * m, int(H * 0.075))
        d.multiline_text((W / 2, int(H * 0.06)), texto, font=f, fill=a.color, anchor="ma", align="center", spacing=int(f.size * 0.15))

    if a.pie:
        d = ImageDraw.Draw(im)
        f = fuente(a.fuente, int(H * 0.03))
        tw = d.textlength(a.pie, font=f)
        x0, y1 = (W - tw) / 2 - 28, H - int(H * 0.035)
        y0 = y1 - f.size - 24
        d.rounded_rectangle([x0, y0, x0 + tw + 56, y1], radius=(y1 - y0) // 2, fill=(255, 255, 255, 235))
        d.text((W / 2, (y0 + y1) / 2), a.pie, font=f, fill=a.color, anchor="mm")

    if a.logo and a.etiqueta:
        lg = Image.open(a.logo[0]).convert("RGBA")
        ew, eh = int(W * 0.24), int(H * 0.15)
        lg.thumbnail((int(ew * 0.86), int(eh * 0.8)))
        et = Image.new("RGBA", (ew, eh), (0, 0, 0, 0))
        ImageDraw.Draw(et).rounded_rectangle([0, 0, ew - 1, eh - 1], radius=int(eh * 0.1), fill=(244, 244, 242, 255))
        et.alpha_composite(lg, ((ew - lg.width) // 2, (eh - lg.height) // 2))
        im.alpha_composite(et, ((W - ew) // 2, int(H * 0.55)))
    elif a.logo:
        lado = int(H * 0.16)
        x = W - m
        for ruta in reversed(a.logo):
            lg = Image.open(ruta).convert("RGBA")
            lg.thumbnail((lado, lado))
            x -= lg.width
            im.alpha_composite(lg, (x, H - m - lg.height if a.titulo else m))
            x -= int(lado * 0.2)

    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(a.out)
    print("OK", a.out)


if __name__ == "__main__":
    main()
