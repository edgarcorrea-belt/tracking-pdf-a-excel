"""Pipeline automático: PDF o imágenes -> spec.json (lo escribe el modelo) -> revisión -> Excel."""
import os, re, json, glob, base64, unicodedata, shutil, subprocess, time

import tracking_kit as tk

BASE = os.path.dirname(os.path.abspath(__file__))
GUIDE = os.path.join(BASE, "COMO_ARMAR_EXCEL_TRACKING.md")
CONFIG = os.path.join(BASE, "config.json")

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-pro")
ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")
REVIEW_PASSES = int(os.environ.get("REVIEW_PASSES", "1"))


# ----------------------------------------------------------------------------- configuración
def load_config():
    cfg = {"provider": "", "api_key": "", "owner": "Edgar Correa"}
    if os.path.exists(CONFIG):
        cfg.update(json.load(open(CONFIG, encoding="utf-8")))
    if not cfg["api_key"]:
        if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
            cfg.update(provider="gemini", api_key=os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))
        elif os.environ.get("ANTHROPIC_API_KEY"):
            cfg.update(provider="anthropic", api_key=os.environ["ANTHROPIC_API_KEY"])
    if not cfg["api_key"] and cfg["provider"] in ("", None) and shutil.which("gemini"):
        cfg["provider"] = "gemini-cli"          # Gemini CLI ya logueado con la cuenta de la empresa: no hace falta API key
    return cfg


def uses_cli(cfg=None):
    cfg = cfg or load_config()
    return cfg.get("provider") == "gemini-cli"


def run_with_gemini_cli(src, job, tab, owner, log=print, timeout=1800):
    """Le delega todo a Gemini CLI (comando /tracking de .gemini/commands). Devuelve la ruta del Excel."""
    exe = shutil.which("gemini")
    if not exe:
        raise RuntimeError("No encuentro el comando 'gemini'. Instalá Gemini CLI o configurá una API key.")
    rel_src = os.path.relpath(src, BASE); rel_job = os.path.relpath(job, BASE)
    args = (f"{rel_src} — nombre del flujo: \"{tab}\"; owner: \"{owner}\". "
            f"Usá {rel_job}/trabajo como carpeta de trabajo y guardá el Excel final dentro de {rel_job}/")
    cmd = [exe, "--yolo", "-p", f"/tracking {args}"]
    log("El modelo (Gemini CLI) está leyendo las pantallas y armando el Excel…")
    start = time.time()
    with open(os.path.join(job, "gemini_cli.log"), "w", encoding="utf-8") as out:
        proc = subprocess.Popen(cmd, cwd=BASE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in proc.stdout:
            out.write(line); out.flush()
            t = line.strip()
            if t: log("Gemini CLI: " + t[:140])
            if time.time() - start > timeout:
                proc.kill(); raise RuntimeError("Gemini CLI tardó demasiado.")
        proc.wait()
    found = [f for f in glob.glob(os.path.join(job, "**", "Tracking_*.xlsx"), recursive=True)] or \
            [f for f in glob.glob(os.path.join(BASE, "**", "Tracking_*.xlsx"), recursive=True) if os.path.getmtime(f) >= start]
    if not found:
        raise RuntimeError("Gemini CLI terminó pero no generó el Excel. Mirá gemini_cli.log en la carpeta del trabajo.")
    xlsx = max(found, key=os.path.getmtime)
    if not xlsx.startswith(job):
        shutil.copy(xlsx, job); xlsx = os.path.join(job, os.path.basename(xlsx))
    return xlsx


def save_config(**kw):
    cfg = load_config(); cfg.update({k: v for k, v in kw.items() if v is not None})
    json.dump(cfg, open(CONFIG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return cfg


def tab_from_filename(name):
    stem = os.path.splitext(os.path.basename(name))[0]
    stem = re.sub(r"^[0-9a-f]{8}-", "", stem)              # prefijos de subida tipo 1a2b3c4d-
    stem = re.sub(r"[_\-\s]+\d+$", "", stem)                 # Navegación_1 -> Navegación
    stem = re.sub(r"[_\-]+", " ", stem).strip()
    return stem[:1].upper() + stem[1:] if stem else "Flujo"


# ----------------------------------------------------------------------------- prompts
def rules_text():
    md = open(GUIDE, encoding="utf-8").read()
    i = md.find("## 2."); j = md.find("## 7.")
    return md[i:j] if i != -1 and j != -1 else md


def build_prompt(n_cards, tab, section, owner, extra):
    return f"""Sos un analista de tracking. Te paso hojas de contacto con {n_cards} pantallas de un flujo de Figma,
recortadas y etiquetadas c01, c02, ... (en rojo, arriba a la izquierda de cada pantalla). Cada pantalla tiene una grilla
celeste cada 10% (0.1 ... 0.9) para leer coordenadas como fracción del ancho (x) y del alto (y) de ESA pantalla.

Escribí el spec.json del flujo siguiendo EXACTAMENTE estas reglas:

{rules_text()}

Datos fijos: "tab": "{tab}", "section": "{section}", "owner": "{owner}", "title": "{tab} — event catalog".

Indicaciones:
- Una entrada en "screens" por cada card que sea una pantalla real (ignorá notas o cuadros de texto), en el orden del flujo.
- "card" es el número de la etiqueta (c03 -> 3).
- Por cada botón, link, ícono tocable, opción seleccionable o tab visible, un elemento en "buttons", con x/y donde va el
  número: pegado al costado derecho del botón o sobre su ícono, sin tapar el texto.
- Solo lo que se ve en las pantallas. No agregues "extraParams" salvo pedido explícito.
{('- Pedido adicional del usuario: ' + extra) if extra else ''}

Respondé SOLO con el JSON (sin texto alrededor, sin ```).
"""


def review_prompt(spec):
    return f"""Estas imágenes son las mismas pantallas con los números dibujados según este spec.json:

{json.dumps(spec, ensure_ascii=False, indent=1)}

Revisá cada pantalla (p01 = primera entrada de "screens", p02 = la segunda, etc.) y corregí el spec:
- Cada número azul tiene que quedar pegado a SU botón (el botón número N es buttons[N-2]), sin tapar el texto.
  Si quedó lejos, encima de otra cosa o sobre el texto, ajustá x / y.
- Si hay un botón, link, ícono tocable o tab visible sin número, agregalo a "buttons" con su x / y.
- Si un número está sobre algo que no es interactivo, sacá ese botón.
- Revisá que screenName / buttonName sigan las reglas (snake_case, inglés, describen la pantalla o la acción).
No cambies "tab", "section" ni "owner". Devolvé el spec.json COMPLETO corregido (si está todo bien, el mismo).
Respondé SOLO con el JSON (sin texto alrededor, sin ```).
"""


# ----------------------------------------------------------------------------- modelos
def call_gemini_cli(prompt, images):
    exe = shutil.which("gemini")
    if not exe:
        raise RuntimeError("No encuentro el comando 'gemini'. Instalá Gemini CLI o configurá una API key.")
    img_refs = " ".join(f"@{os.path.relpath(p, BASE)}" for p in images)
    full_prompt = f"{img_refs}\n\n{prompt}"
    cmd = [exe, "-p", full_prompt]
    res = subprocess.run(cmd, cwd=BASE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Gemini CLI devolvió código de error {res.returncode}:\n{res.stdout}")
    return res.stdout


def call_model(provider, api_key, prompt, images):
    if provider == "gemini-cli":
        return call_gemini_cli(prompt, images)
    if provider == "gemini":
        from google import genai
        from PIL import Image
        client = genai.Client(api_key=api_key)
        resp = client.models.generate_content(model=GEMINI_MODEL, contents=[prompt] + [Image.open(p) for p in images],
                                              config={"response_mime_type": "application/json"})
        return resp.text
    if provider == "anthropic":
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        content = [{"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                                 "data": base64.b64encode(open(p, "rb").read()).decode()}} for p in images]
        content.append({"type": "text", "text": prompt})
        resp = client.messages.create(model=ANTHROPIC_MODEL, max_tokens=16000, messages=[{"role": "user", "content": content}])
        return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    raise ValueError(f"Proveedor desconocido: {provider!r}. Usá 'gemini', 'anthropic' o 'gemini-cli'.")


def extract_json(text):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    i, j = t.find("{"), t.rfind("}")
    if i == -1 or j == -1:
        raise ValueError("El modelo no devolvió un JSON.")
    return json.loads(t[i:j + 1])


def validate_spec(spec, n_cards):
    """Normaliza lo que devuelve el modelo para que el build no falle."""
    out = []
    for s in spec.get("screens", []):
        try:
            card = int(s.get("card"))
        except Exception:
            continue
        if not 1 <= card <= n_cards:
            continue
        s["card"] = card
        s.setdefault("title", f"Pantalla {card}"); s.setdefault("screenName", f"screen_{card}")
        s.setdefault("screenType", "info_screen"); s.setdefault("subsection", spec.get("section", ""))
        s["kind"] = "open" if s.get("kind") == "open" else "load"
        s["priority"] = s.get("priority") if s.get("priority") in ("High", "Medium", "Low") else "Medium"
        s.setdefault("description", "")
        btns = []
        for b in s.get("buttons", []) or []:
            try:
                b["x"] = min(max(float(b["x"]), 0.02), 0.98); b["y"] = min(max(float(b["y"]), 0.02), 0.98)
            except Exception:
                continue
            if not b.get("buttonName"):
                continue
            b["priority"] = b.get("priority") if b.get("priority") in ("High", "Medium", "Low") else "Medium"
            b.setdefault("description", "")
            btns.append(b)
        s["buttons"] = btns
        out.append(s)
    if not out:
        raise ValueError("El spec no tiene pantallas válidas.")
    spec["screens"] = out
    return spec


def skeleton(n_cards, tab, section, owner):
    return {"tab": tab, "section": section, "owner": owner, "title": f"{tab} — event catalog",
            "screens": [{"card": k, "title": f"Pantalla {k}", "screenName": f"screen_{k}", "screenType": "info_screen",
                         "subsection": "", "kind": "load", "priority": "Medium", "description": "",
                         "buttons": []} for k in range(1, n_cards + 1)]}


# ----------------------------------------------------------------------------- pasos
def build_excel(job):
    spec_path = os.path.join(job, "spec.json")
    tk.preview(job, spec_path)
    spec = json.load(open(spec_path, encoding="utf-8"))
    plain = unicodedata.normalize("NFKD", spec.get("tab", "Flujo")).encode("ascii", "ignore").decode()
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", plain).strip("_") or "Flujo"
    for old in glob.glob(os.path.join(job, "Tracking_*.xlsx")): os.remove(old)
    xlsx = os.path.join(job, f"Tracking_{name}.xlsx")
    tk.build(job, spec_path, xlsx)
    return xlsx


def run_auto(src, job, tab=None, section=None, owner=None, provider=None, api_key=None, extra="", log=print):
    """PDF / imagen / carpeta -> Excel, sin intervención. Devuelve la ruta del Excel."""
    cfg = load_config()
    provider = provider or cfg["provider"]; api_key = api_key or cfg["api_key"]
    owner = owner if owner is not None else cfg.get("owner", "")
    tab = tab or tab_from_filename(src); section = section or tab
    os.makedirs(job, exist_ok=True)
    log("1/4 Recortando pantallas…")
    tk.detect(src, job)
    n = len(json.load(open(os.path.join(job, "cards.json")))["cards"])
    if n == 0:
        raise RuntimeError("No se detectaron pantallas. Si es una captura del canvas, probá con las pantallas exportadas por separado.")
    spec_path = os.path.join(job, "spec.json")
    if not api_key and provider != "gemini-cli":
        json.dump(skeleton(n, tab, section, owner), open(spec_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        raise RuntimeError("Falta la API key del modelo (Gemini o Claude): sin ella no se pueden identificar los botones.")
    sheets = sorted(glob.glob(os.path.join(job, "sheet*.png")))
    log(f"2/4 El modelo está leyendo {n} pantallas…")
    raw = call_model(provider, api_key, build_prompt(n, tab, section, owner, extra), sheets)
    open(os.path.join(job, "respuesta_modelo.txt"), "w", encoding="utf-8").write(raw)
    spec = validate_spec(extract_json(raw), n); spec.update(tab=tab, section=section, owner=owner)
    json.dump(spec, open(spec_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    for k in range(REVIEW_PASSES):
        log(f"3/4 Revisando la ubicación de los números (pasada {k + 1})…")
        tk.preview(job, spec_path)
        previews = sorted(glob.glob(os.path.join(job, "preview_sheet*.png")))
        try:
            raw = call_model(provider, api_key, review_prompt(spec), previews)
            open(os.path.join(job, f"respuesta_revision_{k + 1}.txt"), "w", encoding="utf-8").write(raw)
            spec = validate_spec(extract_json(raw), n); spec.update(tab=tab, section=section, owner=owner)
            json.dump(spec, open(spec_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        except Exception as e:                       # si la revisión falla, seguimos con el spec anterior
            log(f"   (la revisión no se pudo aplicar: {e}; se usa la versión anterior)")
    log("4/4 Armando el Excel…")
    return build_excel(job)
