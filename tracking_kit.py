#!/usr/bin/env python3
"""
tracking_kit.py — Figma PDF -> Excel de tracking (catálogo con screenshots + tabla AVO/DQD).

Comandos:
  python tracking_kit.py detect  <flujo.pdf | imagen.png | carpeta_de_imagenes> <carpeta>   # detecta y recorta
  python tracking_kit.py preview <carpeta> <spec.json>          # dibuja los marcadores para revisarlos
  python tracking_kit.py build   <carpeta> <spec.json> <salida.xlsx>

Requisitos: poppler-utils (pdftoppm), Python 3 con pillow, numpy, scipy, openpyxl.
"""
import sys, os, json, re, math, subprocess, glob

from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None

# ----------------------------------------------------------------------------- estilos
C = dict(
    sheet_title="FF1A1A1A", legend="FF6B7280",
    screen_fill="FFF5E6A8", screen_text="FF3A2E00",
    load_fill="FFD9D2E9", load_text="FF6C3FB5",
    open_fill="FFFCE8C3", open_text="FF9A5B00",
    btn_fill="FFCFE2F3", btn_text="FF1B4F91",
    desc_fill="FFF6F6F8", desc_text="FF555555",
    hdr_fill="FF1F2A44", mand_fill="FFB02523", white="FFFFFFFF",
    high="FFC0392B", medium="FFB7950B", low="FF808A9D", border="FFD0D5DD",
)
MARKER = {"load": "#A78BFA", "open": "#F5A623", "button": "#4F7EFF"}
BLOCK_WIDTHS = [15, 26, 16, 12, 34, 3]          # parámetro, ejemplo, descripción, prioridad, regex, separador
IMG_W = 250                                     # ancho del screenshot en el Excel (px)
ROW_PX = 21                                     # alto de fila por defecto (15.75 pt)
EMU = 9525
LOAD_POS = (0.08, 0.04)                         # marcador 1 (evento de carga), arriba a la izquierda

PARAM_DESC = dict(eventAction="Nombre del evento", screenName="Nombre técnico de la pantalla",
                  screenType="Tipo de pantalla", section="Sección en la app", subsection="Subsección en la app",
                  buttonName="Nombre del botón tocado")
MANDATORY_AVO = {"screenType", "screenName", "pageUrlPath", "pageType", "dataSource"}
DEFAULT_GLOBALS = [("sessionId", "1790012345123.8831"), ("partnerId", "58213946"),
                   ("payloadTimestamp", "2026-11-23 15:42:10 UTC"), ("globalEntityId", "PY_DO"),
                   ("platform", "android | ios"), ("brand", "peya"), ("serialId", None),
                   ("locationCity", None), ("productType", None)]
FONT_PATHS = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf",
              "/System/Library/Fonts/Helvetica.ttc", "/Library/Fonts/Arial Bold.ttf", "/Library/Fonts/Arial.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
              "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf"]


def font(size):
    for p in FONT_PATHS:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


# ----------------------------------------------------------------------------- detect + crop
IMG_EXT = (".png", ".jpg", ".jpeg", ".webp")


def _find_cards(a):
    """Busca rectángulos con tamaño de pantalla de celular en un canvas a escala ~72 dpi."""
    import numpy as np
    from scipy import ndimage
    vals, counts = np.unique(a[::7, ::7].reshape(-1, 3), axis=0, return_counts=True)
    light = [(c, v) for v, c in zip(vals, counts) if 230 <= v.min() and v.max() <= 252]
    bg = max(light, key=lambda t: t[0])[1] if light else np.array([244, 245, 246])
    mask = ndimage.binary_opening(np.abs(a - bg).sum(2) > 12, structure=np.ones((9, 9)))
    lab, _ = ndimage.label(mask)
    cards = []
    for sl in ndimage.find_objects(lab):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if 300 < w < 480 and 500 < h < 1400:       # tamaño típico de una pantalla de celular en el canvas
            cards.append([sl[1].start, sl[0].start, w, h])
    cards.sort(key=lambda c: (c[1] // 250, c[0]))   # filas de arriba hacia abajo, izquierda a derecha
    return cards


def _is_single_screen(im):
    r = im.height / im.width
    return 1.6 <= r <= 2.6


def _save_card(im, path):
    im = im.convert("RGB")
    if im.width < 780:                               # mismo tamaño de trabajo que los recortes del PDF
        im = im.resize((780, round(im.height * 780 / im.width)), Image.LANCZOS)
    im.save(path)


def detect(src, out):
    """src puede ser: un PDF de Figma, una imagen (captura del canvas o de una sola pantalla) o una carpeta de imágenes."""
    import numpy as np
    os.makedirs(f"{out}/cards", exist_ok=True)
    for f in glob.glob(f"{out}/cards/*.png"): os.remove(f)
    cards = []
    if os.path.isdir(src):                                       # carpeta: cada imagen es una pantalla
        files = sorted(f for f in glob.glob(os.path.join(src, "*")) if f.lower().endswith(IMG_EXT))
        for i, f in enumerate(files, 1):
            _save_card(Image.open(f), f"{out}/cards/c{i:02d}.png"); cards.append(os.path.basename(f))
        Image.new("RGB", (10, 10), "white").save(f"{out}/canvas.png")
    elif src.lower().endswith(".pdf"):
        subprocess.run(["pdftoppm", "-r", "72", "-png", "-singlefile", src, f"{out}/canvas"], check=True,
                       stderr=subprocess.DEVNULL)
        a = np.asarray(Image.open(f"{out}/canvas.png").convert("RGB")).astype(np.int16)
        cards = _find_cards(a)
        for i, (x, y, w, h) in enumerate(cards, 1):
            subprocess.run(["pdftoppm", "-r", "144", "-x", str(x * 2 - 4), "-y", str(y * 2 - 4), "-W", str(w * 2 + 8),
                            "-H", str(h * 2 + 8), "-png", "-singlefile", src, f"{out}/cards/c{i:02d}"], check=True,
                           stderr=subprocess.DEVNULL)
    else:                                                        # una imagen
        im = Image.open(src).convert("RGB")
        im.save(f"{out}/canvas.png")
        found, scale = [], 1.0
        for sc in (1.0, 0.5, 0.25, 2.0, 0.75, 1.5, 0.33):        # probamos escalas hasta que las pantallas tengan tamaño ~72 dpi
            small = im if sc == 1.0 else im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))))
            found = _find_cards(np.asarray(small).astype(np.int16))
            if found: scale = sc; break
        if found:
            for i, (x, y, w, h) in enumerate(found, 1):
                box = (max(0, round((x - 2) / scale)), max(0, round((y - 2) / scale)),
                       min(im.width, round((x + w + 2) / scale)), min(im.height, round((y + h + 2) / scale)))
                _save_card(im.crop(box), f"{out}/cards/c{i:02d}.png")
            cards = [[round(v / scale) for v in c] for c in found]
        elif _is_single_screen(im):                              # captura de una sola pantalla
            _save_card(im, f"{out}/cards/c01.png"); cards = [[0, 0, im.width, im.height]]
    json.dump({"source": os.path.abspath(src), "cards": cards}, open(f"{out}/cards.json", "w"), indent=1)
    contact_sheets(out, grid=True)
    print(f"{len(cards)} pantallas -> {out}/cards/  ·  hojas de contacto: {out}/sheet*.png  ·  canvas: {out}/canvas.png")
    if not cards:
        print("No se detectaron pantallas. Probá exportar cada pantalla como imagen y pasá la carpeta.")


def contact_sheets(out, grid=False, src="cards", prefix="sheet"):
    fs = sorted(glob.glob(f"{out}/{src}/*.png"))
    f = font(16)
    for k in range(0, len(fs), 4):
        ims = []
        for p in fs[k:k + 4]:
            im = Image.open(p).convert("RGB")
            im = im.resize((500, round(im.height * 500 / im.width)))
            if grid:                                 # grilla cada 10% para estimar coordenadas de marcadores
                d = ImageDraw.Draw(im)
                for t in range(1, 10):
                    x, y = im.width * t / 10, im.height * t / 10
                    d.line([(x, 0), (x, im.height)], fill=(0, 170, 255), width=1)
                    d.line([(0, y), (im.width, y)], fill=(0, 170, 255), width=1)
                    d.text((x + 2, 2), f".{t}", fill=(0, 120, 220), font=font(12))
                    d.text((2, y + 2), f".{t}", fill=(0, 120, 220), font=font(12))
            ims.append((os.path.basename(p)[:-4], im))
        H = max(i.height for _, i in ims) + 30
        sh = Image.new("RGB", (510 * len(ims), H), "white")
        d = ImageDraw.Draw(sh)
        for j, (name, im) in enumerate(ims):
            sh.paste(im, (j * 510, 30)); d.text((j * 510 + 5, 5), name, fill="red", font=f)
        sh.save(f"{out}/{prefix}{k // 4:02d}.png")


# ----------------------------------------------------------------------------- spec helpers
def load_spec(path):
    spec = json.load(open(path, encoding="utf-8"))
    for s in spec["screens"]:
        s.setdefault("kind", "load"); s.setdefault("buttons", []); s.setdefault("extraParams", [])
        s.setdefault("priority", "Medium"); s.setdefault("loadMarker", list(LOAD_POS))
    spec.setdefault("owner", "")
    spec.setdefault("globals", [list(g) for g in DEFAULT_GLOBALS])
    return spec


def event_name(s):
    return s.get("eventName") or f"{s['screenName']}.{'opened' if s['kind'] == 'open' else 'loaded'}"


def markers(s):
    out = [(1, tuple(s["loadMarker"]), s["kind"])]
    for i, b in enumerate(s["buttons"], 2):
        out.append((i, (b["x"], b["y"]), "button"))
    return out


def badge(n, color, path):
    S = 112
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((3, 3, S - 4, S - 4), fill=color, outline="white", width=6)
    d.text((S / 2, S / 2 + 1), str(n), fill="white", font=font(68 if n < 10 else 54), anchor="mm")
    im.save(path)


def preview(out, spec_path):
    spec = load_spec(spec_path)
    os.makedirs(f"{out}/preview", exist_ok=True)
    for f in glob.glob(f"{out}/preview/*.png"): os.remove(f)
    for i, s in enumerate(spec["screens"], 1):
        im = Image.open(f"{out}/cards/c{s['card']:02d}.png").convert("RGB"); d = ImageDraw.Draw(im)
        for n, (px, py), k in markers(s):
            cx, cy = px * im.width, py * im.height
            R = 36
            d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=MARKER[k], outline="white", width=4)
            d.text((cx, cy + 1), str(n), fill="white", anchor="mm", font=font(46 if n < 10 else 36))
        im.thumbnail((500, 1400)); im.save(f"{out}/preview/p{i:02d}.png")
    contact_sheets(out, src="preview", prefix="preview_sheet")
    print(f"Revisá {out}/preview_sheet*.png: cada número tiene que caer sobre su botón, sin tapar el texto.")


# ----------------------------------------------------------------------------- regex
def esc(v):
    return re.sub(r"([.^$*+?{}\[\]\\|()])", r"\\\1", v)


def alt(vals):
    return "^(" + "|".join(esc(v) for v in sorted(set(vals))) + ")$"


FORMAT_RX = {"amount": r"^\d+(\.\d{1,2})?$", "feeAmount": r"^\d+(\.\d{1,2})?$", "currency": r"^DOP$",
             "retryCount": r"^\d+$", "latencyMs": r"^\d+$", "statusCode": r"^\d{3}$",
             "sessionId": r"^\d+\.\d+$", "partnerId": r"^\d+$",
             "payloadTimestamp": r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} UTC$", "brand": r"^peya$",
             "deviceId": r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-4[0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$"}
TEXT_RX = r"^[ñáéíóúüÑÁÉÍÓÚÜa-zA-Z0-9 _.,:;/()+\-]+$"


def regex_for(name, examples, given=None):
    """Devuelve (regex, fuente). Prioridad: la que trae el spec > formato conocido > lista de valores > genérica."""
    if given:
        return given, "spec"
    ex = [str(e) for e in examples if e not in (None, "")]
    if name in ("screenName", "screenType", "section", "subsection", "buttonName", "eventAction"):
        return alt(ex), "lista de valores"
    if name in FORMAT_RX:
        return FORMAT_RX[name], "formato"
    if any(" | " in e for e in ex):
        vals = [v.strip() for e in ex for v in e.split("|")]
        return alt(vals), "lista de valores"
    if ex and all(re.match(r"^[a-z0-9_]+$", e) for e in ex):
        return r"^[a-z0-9_]+$", "genérica snake_case (revisar)"
    return TEXT_RX, "genérica texto libre (revisar)"


def regex_ok(rx, examples):
    vals = [v.strip() for e in examples if e for v in (str(e).split("|") if " | " in str(e) else [str(e)])]
    return all(re.match(rx, v) for v in vals) if vals else None


# ----------------------------------------------------------------------------- build
def build(out, spec_path, xlsx):
    from openpyxl import Workbook
    from openpyxl.drawing.image import Image as XLImage
    from openpyxl.drawing.spreadsheet_drawing import OneCellAnchor, AnchorMarker
    from openpyxl.drawing.xdr import XDRPositiveSize2D
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter as CL

    spec = load_spec(spec_path)
    section, owner, tab = spec["section"], spec["owner"], spec["tab"]
    os.makedirs(f"{out}/xl_img", exist_ok=True)
    for f in glob.glob(f"{out}/xl_img/badge_*.png"):
        try: os.remove(f)
        except OSError: pass
    thin = Side(style="thin", color=C["border"]); BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
    fill = lambda c: PatternFill("solid", fgColor=c)

    def style(cell, kind):
        a = Alignment(vertical="top", wrap_text=True)
        if kind == "screen":
            cell.font = Font(name="Arial", size=11, bold=True, color=C["screen_text"]); cell.fill = fill(C["screen_fill"])
            cell.alignment = Alignment(horizontal="center", vertical="center")
        elif kind in ("load", "open", "button"):
            f, t = {"load": ("load_fill", "load_text"), "open": ("open_fill", "open_text"),
                    "button": ("btn_fill", "btn_text")}[kind]
            cell.font = Font(name="Consolas", size=11, bold=True, color=C[t]); cell.fill = fill(C[f])
            cell.alignment = Alignment(vertical="center")
        elif kind == "desc":
            cell.font = Font(name="Arial", size=9, italic=True, color=C["desc_text"]); cell.fill = fill(C["desc_fill"])
            cell.alignment = a
        elif kind in ("hdr", "mand"):
            cell.font = Font(name="Arial", size=10, bold=True, italic=True, color=C["white"])
            cell.fill = fill(C["hdr_fill" if kind == "hdr" else "mand_fill"])
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); cell.border = BOX
        elif kind == "pname":
            cell.font = Font(name="Consolas", size=9, bold=True, color="FF1F2A44"); cell.alignment = a; cell.border = BOX
        elif kind == "mono":
            cell.font = Font(name="Consolas", size=9); cell.alignment = a; cell.border = BOX
        elif kind == "text":
            cell.font = Font(name="Arial", size=9); cell.alignment = a; cell.border = BOX
        elif kind in ("High", "Medium", "Low"):
            cell.font = Font(name="Arial", size=9, bold=True, color=C[kind.lower()])
            cell.alignment = Alignment(horizontal="center", vertical="center"); cell.border = BOX

    def put(ws, r, c, v, kind, merge_to=None):
        cell = ws.cell(r, c, v); style(cell, kind)
        if merge_to:
            for cc in range(c + 1, merge_to + 1): style(ws.cell(r, cc), kind)
            ws.merge_cells(start_row=r, start_column=c, end_row=r, end_column=merge_to)

    # ---- recolectar valores para las regex (todo sale del spec)
    ev_vals, var_rows, ev_rows = {}, [], []
    for s in spec["screens"]:
        name = event_name(s)
        base = [("screenName", s["screenName"], "High"), ("screenType", s["screenType"], "Medium"),
                ("section", section, "High"), ("subsection", s["subsection"], "High")]
        props = ev_vals.setdefault(name, dict(desc=s["description"], priority=s["priority"], props={}))
        for p in base + [(x["name"], x.get("example"), x.get("priority", "Medium")) for x in s["extraParams"]]:
            d = props["props"].setdefault(p[0], dict(ex=[], pr=p[2], desc=None, rx=None))
            d["ex"].append(p[1])
        for x in s["extraParams"]:
            d = props["props"][x["name"]]; d["desc"] = x.get("description"); d["rx"] = x.get("regex")
        for b in s["buttons"]:
            var_rows.append((s, b))

    # ---- hoja del catálogo
    wb = Workbook()
    rs = wb.active; rs.title = "Resumen general"
    ws = wb.create_sheet(tab)
    ws.sheet_view.showGridLines = False; ws.freeze_panes = "B4"
    ws.page_setup.orientation = "landscape"; ws.page_setup.fitToHeight = 0
    ws.column_dimensions["A"].width = 3
    ws.cell(1, 2, spec.get("title") or f"{tab} — event catalog").font = Font(name="Arial", size=14, bold=True, color=C["sheet_title"])
    ws.cell(2, 2, "● morado = .loaded     ● azul = button.clicked     ● ámbar = .opened (modales / bottom sheets)     ● prioridad: High / Medium / Low").font = Font(name="Arial", size=9, color=C["legend"])
    ws.row_dimensions[1].height = 21.75; ws.row_dimensions[3].height = 19.5

    def col_px(c):
        return int(ws.column_dimensions[CL(c)].width * 7 + 5)

    def anchor_at(c0, r0, x, y, w, h):
        c, r = c0, r0
        while x >= col_px(c): x -= col_px(c); c += 1
        while y >= ROW_PX: y -= ROW_PX; r += 1
        return OneCellAnchor(_from=AnchorMarker(col=c - 1, colOff=int(x * EMU), row=r - 1, rowOff=int(y * EMU)),
                             ext=XDRPositiveSize2D(int(w * EMU), int(h * EMU)))

    HDR = ["parameter", "example", "parameter description", "parameter priority", "regex (AVO / DQD)"]
    desc_rows, stats = {}, []

    def rx_event(ev, prop, ex):
        if prop == "eventAction": return alt([ev])
        d = ev_vals[ev]["props"][prop]
        return regex_for(prop, d["ex"], d["rx"])[0]

    for i, s in enumerate(spec["screens"]):
        c0 = 2 + i * 6
        for k, wdt in enumerate(BLOCK_WIDTHS): ws.column_dimensions[CL(c0 + k)].width = wdt
        put(ws, 3, c0, f"{i + 1}) {s['title']}", "screen", merge_to=c0 + 4)
        src = Image.open(f"{out}/cards/c{s['card']:02d}.png").convert("RGB")
        shot = src.resize((352, round(src.height * 352 / src.width)), Image.LANCZOS)
        sp = f"{out}/xl_img/s{i + 1:02d}.png"; shot.save(sp, optimize=True)
        w, h = IMG_W, round(shot.height * IMG_W / 352)
        img = XLImage(sp); img.width, img.height = w, h; img.anchor = anchor_at(c0, 4, 0, 4, w, h); ws.add_image(img)
        BADGE_PX = 28
        for n, (px, py), k in markers(s):
            bp = f"{out}/xl_img/badge_{k}_{n}.png"
            if not os.path.exists(bp): badge(n, MARKER[k], bp)
            b = XLImage(bp); b.width = b.height = BADGE_PX
            b.anchor = anchor_at(c0, 4, px * w - BADGE_PX // 2, 4 + py * h - BADGE_PX // 2, BADGE_PX, BADGE_PX); ws.add_image(b)
        r = 4 + math.ceil((h + 8) / ROW_PX) + 1
        ev = event_name(s); evs = [ev]
        put(ws, r, c0, f"1) {ev}   ·   prioridad evento: {s['priority']}   ·   owner: {owner}", s["kind"], merge_to=c0 + 4)
        put(ws, r + 1, c0, s["description"], "desc", merge_to=c0 + 4); desc_rows[r + 1] = max(desc_rows.get(r + 1, 0), len(s["description"]))
        for k, v in enumerate(HDR): put(ws, r + 2, c0 + k, v, "hdr")
        params = [("eventAction", ev, "High", None), ("screenName", s["screenName"], "High", None),
                  ("screenType", s["screenType"], "Medium", None), ("section", section, "High", None),
                  ("subsection", s["subsection"], "High", None)] + \
                 [(x["name"], x.get("example"), x.get("priority", "Medium"), x.get("description")) for x in s["extraParams"]]
        rr = r + 3
        for name, ex, pr, d in params:
            put(ws, rr, c0, name, "pname"); put(ws, rr, c0 + 1, ex, "mono"); put(ws, rr, c0 + 2, d or PARAM_DESC.get(name, ""), "text")
            put(ws, rr, c0 + 3, pr, pr); put(ws, rr, c0 + 4, rx_event(ev, name, ex), "mono"); rr += 1
        r = rr + 1
        for j, b in enumerate(s["buttons"], 2):
            evs.append(("button.clicked", b["buttonName"]))
            put(ws, r, c0, f"{j}) button.clicked — {b['buttonName']}   ·   prioridad: {b.get('priority', 'Medium')}   ·   owner: {owner}", "button", merge_to=c0 + 4)
            put(ws, r + 1, c0, b["description"], "desc", merge_to=c0 + 4); desc_rows[r + 1] = max(desc_rows.get(r + 1, 0), len(b["description"]))
            for k, v in enumerate(HDR): put(ws, r + 2, c0 + k, v, "hdr")
            bp = [("eventAction", "button.clicked", "High", None), ("buttonName", b["buttonName"], "High", None),
                  ("screenType", s["screenType"], "Low", None), ("section", section, "Medium", None),
                  ("subsection", s["subsection"], "Medium", None), ("screenName", s["screenName"], "Medium", None)] + \
                 [(x["name"], x.get("example"), x.get("priority", "Medium"), x.get("description")) for x in b.get("extraParams", [])]
            rr = r + 3
            for name, ex, pr, d in bp:
                given = next((x.get("regex") for x in b.get("extraParams", []) if x["name"] == name), None)
                put(ws, rr, c0, name, "pname"); put(ws, rr, c0 + 1, ex, "mono"); put(ws, rr, c0 + 2, d or PARAM_DESC.get(name, ""), "text")
                put(ws, rr, c0 + 3, pr, pr); put(ws, rr, c0 + 4, regex_for(name, [ex], given)[0], "mono"); rr += 1
            r = rr + 1
        put(ws, r, c0, "Mandatory parameters (globales)", "mand", merge_to=c0 + 4)
        for k, g in enumerate(spec["globals"], 1):
            put(ws, r + k, c0, g[0], "pname"); put(ws, r + k, c0 + 1, g[1], "mono")
            put(ws, r + k, c0 + 4, regex_for(g[0], [g[1]] if g[1] else [])[0] if g[1] else "", "mono")
        stats.append((s, evs))
    for row, n in desc_rows.items():
        ws.row_dimensions[row].height = max(18, 12.5 * max(1, math.ceil(n / 110)) + 4)

    # ---- AVO - DQD (las 18 columnas de la query avo.to_dqd_enriched, en el mismo orden)
    COLS = ["eventAction", "eventDefinitionLocal", "priority_event", "owner_evento", "property", "is_mandatory",
            "propertyDefinitionLocal", "owner_property", "priority_property", "propertyValidationRegexLocal",
            "propertyExampleValueLocal", "eventType", "eventVariant", "eventVariantConditionLocal", "isSystemProperty",
            "eventVariantDescriptionLocal", "owner_variant", "example_value"]
    AUX = ["fuente_regex", "regex_valida_ejemplo"]
    rows = []
    for ev, e in ev_vals.items():
        for pn, d in e["props"].items():
            rx, src_ = regex_for(pn, d["ex"], d["rx"])
            ex = d["ex"][0] if len(set(map(str, d["ex"]))) == 1 else " | ".join(sorted(set(map(str, d["ex"]))))
            rows.append([ev, e["desc"], e["priority"], owner, pn, pn in MANDATORY_AVO, d["desc"] or PARAM_DESC.get(pn, ""),
                         owner, d["pr"], rx, ex, "event", None, None, False, None, None, None, src_, regex_ok(rx, d["ex"])])
    for s, b in var_rows:
        bp = [("buttonName", b["buttonName"], "High", None, None), ("screenType", s["screenType"], "Low", None, None),
              ("section", section, "Medium", None, None), ("subsection", s["subsection"], "Medium", None, None),
              ("screenName", s["screenName"], "Medium", None, None)] + \
             [(x["name"], x.get("example"), x.get("priority", "Medium"), x.get("description"), x.get("regex")) for x in b.get("extraParams", [])]
        for pn, ex, pr, d, given in bp:
            rx, src_ = regex_for(pn, [ex], given)
            rows.append(["button.clicked", "Toque de un botón. Cada combinación buttonName + screenName es una variante.",
                         "High", owner, pn, pn in MANDATORY_AVO, d or PARAM_DESC.get(pn, ""), owner, pr, rx, ex, "variant",
                         f"{s['screenName']}__{b['buttonName']}", f"buttonName={b['buttonName']},screenName={s['screenName']}",
                         False, b["description"], owner, None, src_, regex_ok(rx, [ex])])
    av = wb.create_sheet("AVO - DQD")
    for ci, c in enumerate(COLS + AUX, 1):
        cell = av.cell(1, ci, c); cell.font = Font(name="Arial", size=10, bold=True, color=C["white"])
        cell.fill = fill(C["hdr_fill"] if c in COLS else "FF6B7280"); cell.alignment = Alignment(wrap_text=True, vertical="center")
        av.column_dimensions[CL(ci)].width = 40 if "Definition" in c or "Description" in c or "Regex" in c else 18
    for ri, row in enumerate(rows, 2):
        for ci, v in enumerate(row, 1):
            cell = av.cell(ri, ci, v); cell.font = Font(name="Arial", size=9); cell.alignment = Alignment(vertical="top", wrap_text=True)
    av.freeze_panes = "B2"; av.auto_filter.ref = f"A1:{CL(len(COLS + AUX))}{len(rows) + 1}"

    pr = wb.create_sheet("AVO - Prioridad eventos")
    for ci, c in enumerate(["eventAction", "priority_event", "owner_evento", "descripcion"], 1):
        cell = pr.cell(1, ci, c); cell.font = Font(name="Arial", bold=True, color=C["white"]); cell.fill = fill(C["hdr_fill"])
        pr.column_dimensions[CL(ci)].width = [32, 14, 18, 80][ci - 1]
    pev = [(ev, e["priority"], owner, e["desc"]) for ev, e in ev_vals.items()]
    if var_rows: pev.append(("button.clicked", "High", owner, "Toque de un botón (una variante por botón)."))
    for ri, row in enumerate(pev, 2):
        for ci, v in enumerate(row, 1):
            pr.cell(ri, ci, v).font = Font(name="Arial", size=9)

    # ---- Resumen
    rs.sheet_view.showGridLines = False
    rs.column_dimensions["B"].width = 44; rs.column_dimensions["C"].width = 12; rs.column_dimensions["D"].width = 12
    rs["B2"] = f"Resumen — {tab}"; rs["B2"].font = Font(name="Arial", size=14, bold=True)
    loads = sum(1 for s in spec["screens"] if s["kind"] == "load"); opens = len(spec["screens"]) - loads; btns = len(var_rows)
    rs["B3"] = f"{len(spec['screens'])} pantallas · {loads + opens + btns} eventos · owner: {owner}"; rs["B3"].font = Font(name="Arial", size=10, italic=True)
    for k, (lab, n) in enumerate([("Carga de pantalla (.loaded)", loads), ("Modal / bottom sheet (.opened)", opens),
                                  ("Botón (button.clicked)", btns)]):
        rs.cell(5 + k, 2, lab).font = Font(name="Arial"); rs.cell(5 + k, 3, n).font = Font(name="Arial")
        c = rs.cell(5 + k, 4, f"=IF($C$8=0,0,C{5 + k}/$C$8)"); c.number_format = "0.0%"; c.font = Font(name="Arial")
    rs.cell(8, 2, "Total").font = Font(name="Arial", bold=True); rs.cell(8, 3, "=SUM(C5:C7)").font = Font(name="Arial", bold=True)
    rs.cell(10, 2, "Pantallas incluidas").font = Font(name="Arial", bold=True)
    for k, s in enumerate(spec["screens"], 1):
        rs.cell(10 + k, 2, f"{k}) {s['title']}  ·  {event_name(s)}  ·  {len(s['buttons'])} botones").font = Font(name="Arial", size=10)

    wb.save(xlsx)
    bad = [r for r in rows if r[-1] is False]
    revisar = sum(1 for r in rows if "revisar" in r[-2])
    print(f"OK {xlsx}: {len(spec['screens'])} pantallas, {btns} botones, {len(rows)} filas AVO; "
          f"regex que no validan su ejemplo: {len(bad)}; regex genéricas a revisar: {revisar}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "detect" and len(sys.argv) == 4: detect(sys.argv[2], sys.argv[3])
    elif cmd == "preview" and len(sys.argv) == 4: preview(sys.argv[2], sys.argv[3])
    elif cmd == "build" and len(sys.argv) == 5: build(sys.argv[2], sys.argv[3], sys.argv[4])
    else: print(__doc__)
