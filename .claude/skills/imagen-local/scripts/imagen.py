"""Imágenes con ComfyUI en tu PC, sin dejarla trabada.

Prende ComfyUI SOLO para la tanda, con prioridad baja de CPU y memoria de tarjeta reservada para Windows,
genera, y lo apaga SIEMPRE al terminar (también si falla o si pasa el tiempo máximo).

  python imagen.py generar --prompt "a ceramic coffee cup on a wooden table, soft morning light" --formato cuadrado
  python imagen.py generar --prompt "..." --n 3 --out "./fondos"
  python imagen.py estado      # ¿está prendido? ¿cuánta tarjeta usa?
  python imagen.py apagar      # cierra cualquier ComfyUI que haya quedado vivo

Configuración (variables de entorno, opcionales):
  COMFYUI_DIR     carpeta de ComfyUI portable (la que tiene python_embeded/ y ComfyUI/). Por defecto: C:/ComfyUI/ComfyUI_windows_portable
  COMFYUI_SALIDA  carpeta donde se guardan las imágenes. Por defecto: ./imagenes
  COMFYUI_MODELO  nombre del checkpoint en ComfyUI/models/checkpoints. Por defecto: sdxl_lightning_4step.safetensors

Formatos: horizontal 1344x768 → 1280x720 · cuadrado 1024x1024 · vertical 768x1344 → 720x1280.
Solo Windows + tarjeta NVIDIA. Modelo recomendado: SDXL Lightning 4 pasos (~7 GB).
"""
import argparse, io, json, os, random, subprocess, sys, time, urllib.parse, urllib.request
from datetime import date
from pathlib import Path

URL = "http://127.0.0.1:8188"
COMFY = Path(os.environ.get("COMFYUI_DIR", "C:/ComfyUI/ComfyUI_windows_portable"))
SALIDA = Path(os.environ.get("COMFYUI_SALIDA", "imagenes"))
MODELO = os.environ.get("COMFYUI_MODELO", "sdxl_lightning_4step.safetensors")
FLAGS = ["--listen", "127.0.0.1", "--port", "8188", "--disable-auto-launch",
         "--disable-pinned-memory", "--reserve-vram", "3"]
FORMATOS = {"horizontal": ((1344, 768), (1280, 720)),
            "cuadrado": ((1024, 1024), (1024, 1024)),
            "vertical": ((768, 1344), (720, 1280))}
NUEVO_GRUPO, PRIORIDAD_BAJA = 0x00000200, 0x00004000  # CREATE_NEW_PROCESS_GROUP | BELOW_NORMAL_PRIORITY_CLASS
TIEMPO_MAX = 600  # segundos: si la tanda pasa de esto, se apaga igual


def vivo():
    try:
        urllib.request.urlopen(URL + "/system_stats", timeout=2)
        return True
    except Exception:
        return False


def pids_comfy():
    """PIDs de cualquier python que esté corriendo ComfyUI/main.py (este script, el .bat o a mano)."""
    ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
          "Where-Object { $_.CommandLine -like '*ComfyUI*main.py*' } | ForEach-Object { $_.ProcessId }")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    return [int(x) for x in r.stdout.split() if x.strip().isdigit()]


def tarjeta():
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True)
        usada, total = [int(x) for x in r.stdout.strip().splitlines()[0].split(",")]
        return f"tarjeta: {usada / 1024:.1f} de {total / 1024:.0f} GB en uso"
    except Exception:
        return "tarjeta: no se pudo leer"


def apagar(silencioso=False):
    pids = pids_comfy()
    for pid in pids:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
    for _ in range(20):
        if not vivo() and not pids_comfy():
            break
        time.sleep(0.5)
    if not silencioso:
        print(f"ComfyUI apagado ({len(pids)} proceso(s) cerrados). {tarjeta()}" if pids
              else f"ComfyUI ya estaba apagado. {tarjeta()}")


def prender():
    """Devuelve True si lo prendimos nosotros (entonces lo apagamos al final)."""
    if vivo():
        return False
    py = COMFY / "python_embeded" / "python.exe"
    if not py.exists():
        sys.exit(f"No encuentro ComfyUI en {COMFY}. Define COMFYUI_DIR con la carpeta de ComfyUI portable.")
    log = open(COMFY.parent / "servidor.log", "a", encoding="utf-8")
    subprocess.Popen([str(py), "-s", "ComfyUI/main.py", "--windows-standalone-build", *FLAGS],
                     cwd=COMFY, stdout=log, stderr=log, creationflags=NUEVO_GRUPO | PRIORIDAD_BAJA)
    for _ in range(180):
        if vivo():
            return True
        time.sleep(1)
    apagar(silencioso=True)
    sys.exit(f"ComfyUI no respondió en 3 min (ya lo apagué). Revisa {COMFY.parent / 'servidor.log'}")


def flujo(prompt, negativo, seed, ancho, alto):
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": MODELO}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["1", 1]}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"text": negativo, "clip": ["1", 1]}},
        "4": {"class_type": "EmptyLatentImage", "inputs": {"width": ancho, "height": alto, "batch_size": 1}},
        "5": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["2", 0], "negative": ["3", 0],
              "latent_image": ["4", 0], "seed": seed, "steps": 4, "cfg": 1.0, "sampler_name": "euler",
              "scheduler": "sgm_uniform", "denoise": 1.0}},
        "6": {"class_type": "VAEDecode", "inputs": {"samples": ["5", 0], "vae": ["1", 2]}},
        "7": {"class_type": "SaveImage", "inputs": {"images": ["6", 0], "filename_prefix": "imagen-local"}},
    }


def pedir(wf, limite):
    req = urllib.request.Request(URL + "/prompt", data=json.dumps({"prompt": wf}).encode(),
                                 headers={"Content-Type": "application/json"})
    pid = json.load(urllib.request.urlopen(req))["prompt_id"]
    while time.time() < limite:
        h = json.load(urllib.request.urlopen(f"{URL}/history/{pid}"))
        if pid in h:
            st = h[pid].get("status", {})
            if st.get("status_str") == "error":
                raise RuntimeError("ComfyUI dio error: " + json.dumps(st.get("messages", []))[:800])
            img = h[pid]["outputs"]["7"]["images"][0]
            q = urllib.parse.urlencode({"filename": img["filename"], "subfolder": img["subfolder"], "type": img["type"]})
            return urllib.request.urlopen(f"{URL}/view?{q}").read()
        time.sleep(0.3)
    raise TimeoutError(f"La tanda pasó de {TIEMPO_MAX // 60} min")


def generar(a):
    from PIL import Image
    if len(a.prompt.split()) > 55:
        print("Aviso: SDXL solo lee ~75 tokens; el final del prompt se va a perder. Acórtalo.")
    (ancho, alto), final = FORMATOS[a.formato]
    out = Path(a.out) if a.out else SALIDA / date.today().isoformat()
    out.mkdir(parents=True, exist_ok=True)
    seed0 = a.seed if a.seed is not None else random.randint(0, 2**31)
    registro = out / "imagenes.json"
    hechos = json.loads(registro.read_text(encoding="utf-8")) if registro.exists() else []
    lo_prendi = False
    limite = time.time() + TIEMPO_MAX
    try:
        t0 = time.time()
        lo_prendi = prender()
        print(f"ComfyUI listo en {time.time() - t0:.0f} s (prioridad baja).", flush=True)
        for i in range(a.n):
            s = seed0 + i
            t = time.time()
            im = Image.open(io.BytesIO(pedir(flujo(a.prompt.strip(), a.negativo, s, ancho, alto), limite))).convert("RGB")
            if im.size != final:
                im = im.resize(final, Image.LANCZOS)
            nombre = f"{a.prefijo}-{s}.png"
            im.save(out / nombre)
            hechos.append({"archivo": nombre, "seed": s, "prompt": a.prompt, "formato": a.formato,
                           "modelo": MODELO, "segundos": round(time.time() - t, 1)})
            print(f"{out / nombre}  ({time.time() - t:.1f} s)", flush=True)
    finally:
        registro.write_text(json.dumps(hechos, ensure_ascii=False, indent=1), encoding="utf-8")
        if lo_prendi or a.apagar_siempre:
            apagar()
        else:
            print("Ojo: ComfyUI ya estaba prendido antes; no lo apagué. Usa: imagen.py apagar")


def main():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generar")
    g.add_argument("--prompt", required=True, help="escena corta en inglés (nada de texto, logos ni caras)")
    g.add_argument("--negativo", default="text, letters, watermark, logo, blurry, deformed")
    g.add_argument("--formato", choices=list(FORMATOS), default="horizontal")
    g.add_argument("--n", type=int, default=1, help="variantes; por defecto 1 (prueba primero con una)")
    g.add_argument("--seed", type=int, help="repite una imagen que te gustó")
    g.add_argument("--out", help="carpeta de salida")
    g.add_argument("--prefijo", default="imagen")
    g.add_argument("--apagar-siempre", action="store_true", help="apaga aunque ya estuviera prendido")
    sub.add_parser("estado")
    sub.add_parser("apagar")
    a = ap.parse_args()
    if a.cmd == "generar":
        generar(a)
    elif a.cmd == "apagar":
        apagar()
    else:
        pids = pids_comfy()
        print(("PRENDIDO (PID " + ", ".join(map(str, pids)) + ")") if pids else "Apagado", "|", tarjeta())


if __name__ == "__main__":
    main()
