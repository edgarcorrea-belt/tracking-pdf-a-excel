# Cómo armar el Excel de tracking desde un PDF o imágenes de Figma

Instrucciones para cualquier persona o modelo de IA. A partir de un flujo de Figma se arma un Excel de tracking. El flujo puede venir como:

- **Un PDF exportado de Figma.**
- **Una imagen (PNG o JPG) del canvas** con todas las pantallas.
- **Una o varias capturas de pantallas sueltas**, en una carpeta.

El Excel que sale tiene:

- **El catálogo:** una solapa con cada pantalla, su screenshot y números encima de cada botón. Debajo de cada pantalla, sus eventos con los parámetros: ejemplo, descripción, prioridad y regex.
- **AVO - DQD:** la misma información en una tabla, una fila por parámetro, con las 18 columnas de la query `avo.to_dqd_enriched`. Está lista para documentar en AVO y validar con DQD.
- **AVO - Prioridad eventos** y un **Resumen** con los totales.

El trabajo se reparte así:
- **El script `tracking_kit.py`** (al final de este archivo) hace lo mecánico: detecta y recorta las pantallas, pone los screenshots y los números, calcula las regex y arma el Excel.
- **El modelo** mira las pantallas y escribe un archivo `spec.json` que dice qué pantalla es cada una, qué botones tiene y dónde están.

> Regla de oro: **en el Excel va solo lo que se ve en el PDF.** No se agregan parámetros, pantallas ni botones de otros flujos, salvo que quien lo pide lo diga.

## Forma automática: arrastrás el PDF y se descarga el Excel

No hay que hacer nada más que soltar el archivo. Un modelo con visión (Gemini o Claude) mira las pantallas, define los eventos `.loaded` y `.opened`, los botones y sus nombres, y ubica los números. Después **revisa su propio trabajo** sobre la vista previa y corrige lo que haya quedado mal. Con eso se arma el Excel y se descarga solo.

**Instalar (una sola vez)**

- **Python 3.10 o más nuevo:** [python.org](https://www.python.org/downloads/). En Windows, marcá "Add Python to PATH".
- **poppler** (lee el PDF):
  - Mac: `brew install poppler`.
  - Linux: `sudo apt install poppler-utils`.
  - Windows: descargá "poppler for Windows", descomprimilo y agregá su carpeta `bin` al PATH.
- **Una API key del modelo que lee las pantallas:**
  - **Gemini:** [Google AI Studio](https://aistudio.google.com/apikey).
  - **Claude:** [console.anthropic.com](https://console.anthropic.com/).
  - **Sin API key no funciona:** alguien tiene que "ver" la pantalla para saber qué es un botón.

**Opción A: página web (arrastrar y soltar)**

1. Abrí la página:
   - **Mac / Linux:** `bash iniciar_mac_linux.sh`.
   - **Windows:** doble clic en `iniciar_windows.bat`.
   - Se abre sola en **http://localhost:5000**. La primera vez tarda unos minutos porque instala las librerías.
2. **La primera vez**, pegá la API key y el owner por defecto. Quedan guardados en `config.json`, en tu computadora.
3. **Arrastrá el PDF** (o una captura del canvas, o varias capturas juntas) a la zona punteada.
4. Esperá 1–3 minutos. **El Excel se descarga solo.** El nombre del flujo sale del nombre del archivo: `Transferencias.pdf` → solapa "Transferencias".

Si querés ver o retocar algo, abajo está **"Ver la vista previa / corregir a mano"**, que es opcional. Ahí podés editar el `spec.json` y regenerar.

**Opción B: un solo comando**

```bash
python pdf_a_excel.py Transferencias.pdf
python pdf_a_excel.py captura_canvas.png --nombre "Cierre de cuenta"
python pdf_a_excel.py carpeta_con_capturas/
```

El Excel queda al lado del archivo de entrada.
- **La API key** se toma de `config.json` o de las variables de entorno `GEMINI_API_KEY` / `ANTHROPIC_API_KEY`.
- **Para guardarla una vez:** `python pdf_a_excel.py X.pdf --modelo gemini --api-key TU_CLAVE --guardar-clave`.

**Notas**
- **Qué sale de tu computadora:** solo las imágenes de las pantallas, que se mandan al modelo elegido.
- **Otra versión del modelo:** se elige con `GEMINI_MODEL` (por defecto `gemini-2.5-pro`) o `ANTHROPIC_MODEL` (por defecto `claude-sonnet-5-5`).
- **Pasadas de revisión:** `REVIEW_PASSES` (por defecto 1; 0 la desactiva).
- **Revisión final:** conviene una mirada rápida a los nombres de pantallas y botones antes de mandarlo a Data o a desarrollo.
- **Con Gemini CLI o Claude Code, sin la página:** abrí la carpeta y pedí *"Seguí GEMINI.md con @mi_flujo.pdf y armame el Excel"*.

**Archivos de la carpeta**

| Archivo | Para qué |
|---|---|
| `app.py` | La página web (arrastrar y soltar) |
| `pdf_a_excel.py` | El comando de una línea |
| `pipeline.py` | El proceso automático: recorte → modelo → revisión → Excel |
| `tracking_kit.py` | El motor: recorta, dibuja los números y arma el Excel |
| `COMO_ARMAR_EXCEL_TRACKING.md` / `GEMINI.md` | Este instructivo. Las reglas de las secciones 2 a 6 son las que recibe el modelo |
| `requirements.txt` | Librerías de Python |
| `iniciar_mac_linux.sh` / `iniciar_windows.bat` | Instalan todo y abren la página |
| `ejemplos/` | Dos `spec.json` reales (Navegación y Errores genéricos) |

## Con Gemini CLI (ya conectado a tu cuenta, sin API key)

Gemini CLI hace de modelo: lee este archivo (como `GEMINI.md`), corre el script, mira las imágenes y arma el Excel.

1. Descomprimí la carpeta, abrí una terminal adentro y copiá ahí el PDF o las imágenes.
2. Instalá poppler una sola vez (sección 0).
3. Abrí Gemini CLI en esa carpeta y usá el comando incluido:
   ```bash
   gemini
   > /tracking Transferencias.pdf
   ```
   También podés escribirlo con tus palabras: *"Seguí GEMINI.md con @Transferencias.pdf y armame el Excel"*.
4. Aprobá los comandos que te pida correr: `pip`, `python tracking_kit.py …`.
5. El Excel queda en la carpeta, como `Tracking_<Flujo>.xlsx`.

**En una sola línea, sin abrir el chat (modo headless):**

```bash
gemini --yolo -p "/tracking Transferencias.pdf"
```

`--yolo` aprueba los comandos solo. Si tu empresa lo tiene bloqueado, sacalo y aprobá a mano.

**Si los números quedan mal ubicados**, decile: *"abrí trabajo_Transferencias/preview_sheet00.png y corregí los números que no estén pegados a su botón"*. Lo importante es que **abra las imágenes**. Si escribe el `spec.json` sin mirarlas, va a inventar botones.

---

## Forma manual (paso a paso)


## 0. Requisitos

- Python 3, con `pip install pillow numpy scipy openpyxl`.
- poppler (`pdftoppm`):
  - Linux: `apt install poppler-utils`.
  - Mac: `brew install poppler`.
- Guardá el script del final como `tracking_kit.py`.

## 1. Detectar y recortar las pantallas

```bash
python tracking_kit.py detect flujo.pdf trabajo          # PDF de Figma
python tracking_kit.py detect canvas.png trabajo         # imagen con todas las pantallas
python tracking_kit.py detect pantalla.png trabajo       # una sola pantalla
python tracking_kit.py detect carpeta_capturas trabajo   # carpeta: cada imagen es una pantalla, en orden alfabético
```

**Con imágenes:**
- **Captura del canvas:** el script busca las pantallas solo, probando distintas escalas.
- **Capturas sueltas:** cada archivo es una pantalla. Conviene numerarlas en el orden del flujo (`01_home.png`, `02_monto.png`…).
- **Si en una captura del canvas no detecta nada** (por ejemplo, porque el fondo es igual al de las pantallas), exportá cada pantalla por separado y pasá la carpeta.

Esto genera:
- `trabajo/cards/c01.png`, `c02.png`, …: cada pantalla recortada en alta resolución, numerada de arriba hacia abajo y de izquierda a derecha.
- `trabajo/sheet00.png`, …: hojas de contacto de 4 pantallas cada una, con una **grilla celeste cada 10 %** para calcular dónde va cada número.
- `trabajo/canvas.png`: el PDF completo en baja resolución.

**Revisá:**
- **Que estén todas las pantallas.** Mirá `canvas.png` y contalas.
- **Si falta alguna** (por ejemplo, una pantalla más alta de lo normal), agregala a mano en `trabajo/cards.json` como `[x, y, ancho, alto]`, en puntos a 72 dpi, y volvé a correr el detect. Antes de volver a correrlo, editá el filtro de tamaño en `detect()`.
- **Que no se haya colado algo que no es una pantalla**, como una nota o un cuadro de texto. Si pasa, simplemente no lo incluyas en el spec.

## 2. Escribir el `spec.json`

Mirá las hojas de contacto y escribí una entrada por pantalla, en el orden del flujo, que no siempre es el orden de las cards:

```json
{
  "tab": "Navegación",
  "section": "Navegación",
  "owner": "Edgar Correa",
  "title": "Navegación — event catalog (PeYa Wallet — República Dominicana)",
  "screens": [
    {
      "card": 2,
      "title": "Home",
      "screenName": "wallet_home",
      "screenType": "home_screen",
      "subsection": "Home",
      "kind": "load",
      "priority": "High",
      "description": "Home de la Wallet con el balance, los accesos rápidos y los últimos movimientos.",
      "buttons": [
        {"buttonName": "profile", "x": 0.11, "y": 0.10, "priority": "Medium",
         "description": "Abre el perfil del usuario ('Hola, María')."},
        {"buttonName": "view_all_movements", "x": 0.81, "y": 0.39, "priority": "Medium",
         "description": "Abre el listado completo de movimientos ('Ver todos')."}
      ]
    }
  ]
}
```

| Campo | Qué poner |
|---|---|
| `tab` | Nombre de la solapa del Excel, que suele ser el nombre del flujo |
| `section` | El valor del parámetro `section` en todos los eventos de esta solapa, con mayúscula inicial y en español |
| `owner` | Owner en AVO (persona o equipo) |
| `card` | El número de card (`c02` → `2`) |
| `title` | Nombre visible del bloque. Las variantes se distinguen con " — estado", por ejemplo "Ingresa el monto — sin saldo" |
| `screenName` | Nombre técnico, en snake_case y en inglés (ver sección 3) |
| `screenType` | Uno de la lista de la sección 3 |
| `subsection` | El paso dentro del flujo, en español: "Monto", "Confirmación", "Resultado"… |
| `kind` | `load` si es una pantalla completa; `open` si es un bottom sheet, un modal o un diálogo que se abre encima |
| `priority` | Prioridad del evento: High, Medium o Low (ver sección 4) |
| `description` | Una o dos frases sobre qué muestra la pantalla. Si es una variante, decir de cuál es |
| `buttons[].buttonName` | Nombre técnico del botón, en snake_case y en inglés: describe la acción |
| `buttons[].x`, `y` | Dónde va el número, como fracción del ancho y del alto de la pantalla (0 a 1), leída de la grilla |
| `buttons[].priority` | High, Medium o Low (ver sección 4) |
| `extraParams` (opcional, en la pantalla o en el botón) | Solo si lo piden explícitamente: `[{"name": "recipientType", "example": "new \| saved", "description": "...", "priority": "Medium"}]`. Se puede agregar `"regex"` para forzar una |
| `loadMarker` (opcional) | Dónde va el número 1, el evento de carga. Por defecto va en `[0.08, 0.04]`, arriba a la izquierda |
| `globals` (opcional, en la raíz) | Lista de `[nombre, ejemplo]` para el bloque de parámetros obligatorios. Por defecto: sessionId, partnerId, payloadTimestamp, globalEntityId, platform, brand, serialId, locationCity, productType |

**Cómo ubicar los números (`x`, `y`):**
- **Dónde ponerlo:** al lado del botón, sobre el borde derecho o sobre el ícono. Nunca encima del texto, para que el texto se siga leyendo.
- **Cómo leer la grilla:** las líneas celestes marcan 0.1, 0.2, … 0.9. Si un botón está a mitad de camino entre 0.3 y 0.4 de alto, su `y` es 0.35.
- **Botones repetidos:** si la misma pantalla aparece en varios estados, cada estado tiene su propio bloque, y cada bloque lleva sus propios números.

## 3. Reglas de nombres (lo más importante)

| Qué | Formato | Bien | Mal |
|---|---|---|---|
| Evento de pantalla | `<screenName>.loaded` / `.opened` (el script lo arma solo) | `transfer_review.loaded` | `TransferReview.Loaded` |
| Evento de botón | Siempre `button.clicked`, y el botón va en `buttonName` | `button.clicked` + `buttonName = transfer` | `transfer_button.clicked` |
| `screenName` | snake_case, en inglés, describe la pantalla | `enter_amount`, `profile`, `main_menu` | `Ingresa el monto`, `pantalla3` |
| `buttonName` | snake_case, en inglés, describe la acción | `save_and_transfer`, `back`, `view_all_movements` | `boton_rojo`, `btn1`, `Guardar` |
| Nombre de parámetro | **camelCase** | `recipientType`, `loginMethod` | `recipient_type`, `RecipientType` |
| Valores de lista | snake_case | `third_party`, `insufficient_funds` | `Otra persona` |
| `section` / `subsection` | Español con mayúscula inicial | `Transferencias`, `Confirmación` | `TRANSFERENCIAS` |

**Más reglas:**
- **Mismo nombre para la misma pantalla en distintos estados** (vacía, con datos, con error, cargando): mismo `screenName`, en bloques separados.
- **Mismo nombre para la misma pantalla en distintos flujos**, por ejemplo `wallet_home` o `biometric_validation`.
- **Los nombres de botón que se repiten mantienen el nombre en todas las pantallas:**
  - `back`: flecha de volver.
  - `close`: la X.
  - `continue`: el CTA "Continuar".
  - `retry`: "Reintentar".
  - `go_to_home` / `back_to_start`: volver al inicio.
  - `help`, `terms`, `privacy`: links del footer.
  - `av_tab_home` / `av_tab_menu`: tabs de la barra inferior.
  - `toggle_balance_visibility`: el ojo del saldo.
  - `toggle_password_visibility`: el ojo de la contraseña.
  - `copy_reference` / `copy_transaction_id`: copiar.

**`screenType` posibles:** `splash_screen`, `info_screen`, `form_screen`, `otp_screen`, `amount_screen`, `review_screen`, `result_screen`, `receipt_screen`, `error_screen`, `list_screen`, `detail_screen`, `menu_screen`, `home_screen`, `login_screen`, `map_screen`, `loader_screen`, `animation_screen`, `confirmation_screen`, `contract_screen`, `terms_screen`, `document_screen`, `bottom_sheet`, `modal`, `system_dialog`, `external_sdk`.

## 4. Prioridad

**Evento (pantalla):**

| Prioridad | Cuándo |
|---|---|
| High | Pasos con acción, validación o resultado en flujos de dinero, identidad o acceso: formularios, código OTP, monto, revisión, éxito o rechazo, errores, Face ID, Home |
| Medium | Pantallas informativas, de transición o de consulta: splash, loaders, intros, perfil, menús, listados |
| Low | Pantallas de lectura, como documentos legales |

**Botón:**

| Prioridad | Cuándo | Ejemplos |
|---|---|---|
| High | CTA principal: hace avanzar el flujo o ejecuta la acción | `continue`, `transfer`, `confirm`, `login`, `retry`, `logout` |
| Medium | Elegir, configurar o navegar a otra sección | `select_bank`, `profile`, `menu_movements`, `view_all_movements` |
| Low | Volver, cerrar, footer, copiar, tabs, mostrar u ocultar | `back`, `close`, `help`, `av_tab_home`, `toggle_balance_visibility` |

**Parámetros base:** el script los completa solo con prioridades fijas.
- Pantalla: eventAction High, screenName High, screenType Medium, section High, subsection High.
- Botón: eventAction High, buttonName High, screenType Low, section Medium, subsection Medium, screenName Medium.

## 5. Regex

El script calcula una regex para cada parámetro:
- **`screenName`, `screenType`, `section`, `subsection`, `buttonName`:** una lista cerrada con los valores exactos, por ejemplo `^(wallet_home)$`.
- **Montos, moneda, enteros, UUID y timestamps:** un patrón de formato.
- **Ejemplos del tipo `a | b`:** una lista `^(a|b)$`.
- **Otros casos:** una regex genérica marcada **"revisar"**. Esas hay que acotarlas con Data.

Al terminar, el build informa cuántas regex no validan su propio ejemplo y cuántas son genéricas. El objetivo es **0 que no validan**.

## 6. Qué NO se trackea

- **Diálogos nativos del sistema:** permisos de Face ID, ubicación o notificaciones, y el menú de compartir. Como pantalla `.opened` con `screenType: system_dialog` y **sin botones**, porque los botones son del sistema operativo.
- **Pantallas internas de un SDK externo** (por ejemplo, MetaMap). Se trackea la entrada, con `screenType: external_sdk`.
- **Notas, flechas y textos explicativos del Figma.** No son pantallas.
- **Datos personales:** nombres, cédula, número de cuenta, teléfono o mail. Nunca van como valor de un parámetro.

## 7. Revisar los números y construir

```bash
python tracking_kit.py preview trabajo spec.json      # genera trabajo/preview_sheet*.png
```

Mirá las previews:
- **Que cada número caiga junto a su botón**, sin tapar el texto.
- **Que el número 1** (morado, o ámbar si es `.opened`) quede arriba a la izquierda.

Corregí `x` e `y` en el spec y repetí hasta que todo esté bien. Después:

```bash
python tracking_kit.py build trabajo spec.json Tracking_<Flujo>.xlsx
```

## 8. Checklist final

- [ ] Todas las pantallas del PDF o de las imágenes están en el spec, y solo esas.
- [ ] Cada botón visible e interactivo tiene su `buttonName` y su número en el screenshot.
- [ ] Los nombres siguen la sección 3.
- [ ] Cada pantalla y cada botón tiene prioridad.
- [ ] El build dice: `regex que no validan su ejemplo: 0`.
- [ ] La cantidad de eventos en AVO - DQD es igual a pantallas + botones. Por ejemplo, 5 pantallas + 21 botones = 26 eventos.
- [ ] Abriste el Excel y los screenshots tienen los números en su lugar.

## 9. Estructura del Excel que sale

| Solapa | Contenido |
|---|---|
| Resumen general | Totales por tipo de evento y lista de pantallas |
| `<tab>` | Un bloque por pantalla, uno al lado del otro. Cada bloque tiene: título; screenshot con números (morado = carga, ámbar = modal, azul = botón); el evento de carga y uno por cada botón (título, descripción y tabla de parámetro, ejemplo, descripción, prioridad y regex); y al final los parámetros obligatorios |
| AVO - DQD | Una fila por evento × parámetro y por botón (variante) × parámetro, con las 18 columnas de la query: eventAction, eventDefinitionLocal, priority_event, owner_evento, property, is_mandatory, propertyDefinitionLocal, owner_property, priority_property, propertyValidationRegexLocal, propertyExampleValueLocal, eventType, eventVariant, eventVariantConditionLocal, isSystemProperty, eventVariantDescriptionLocal, owner_variant y example_value. Cada botón es `eventType = variant`, con la condición `buttonName=X,screenName=Y` |
| AVO - Prioridad eventos | Cada evento con su prioridad y owner |

---

## Anexo: `tracking_kit.py`

Guardá este código como `tracking_kit.py`:

```python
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
FONT_PATHS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
              "C:/Windows/Fonts/arialbd.ttf"]


def font(size):
    for p in FONT_PATHS:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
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
    S = 88
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((2, 2, S - 3, S - 3), fill=color, outline="white", width=5)
    d.text((S / 2, S / 2 + 1), str(n), fill="white", font=font(46 if n < 10 else 38), anchor="mm")
    im.save(path)


def preview(out, spec_path):
    spec = load_spec(spec_path)
    os.makedirs(f"{out}/preview", exist_ok=True)
    for f in glob.glob(f"{out}/preview/*.png"): os.remove(f)
    for i, s in enumerate(spec["screens"], 1):
        im = Image.open(f"{out}/cards/c{s['card']:02d}.png").convert("RGB"); d = ImageDraw.Draw(im)
        for n, (px, py), k in markers(s):
            cx, cy = px * im.width, py * im.height
            d.ellipse((cx - 22, cy - 22, cx + 22, cy + 22), fill=MARKER[k])
            d.text((cx, cy), str(n), fill="white", anchor="mm", font=font(26))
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
        for n, (px, py), k in markers(s):
            bp = f"{out}/xl_img/badge_{k}_{n}.png"
            if not os.path.exists(bp): badge(n, MARKER[k], bp)
            b = XLImage(bp); b.width = b.height = 22
            b.anchor = anchor_at(c0, 4, px * w - 11, 4 + py * h - 11, 22, 22); ws.add_image(b)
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
```

## Anexo: spec de ejemplo completo (Navegación)

```json
{
  "tab": "Navegación",
  "section": "Navegación",
  "owner": "Edgar Correa",
  "title": "Navegación — event catalog (PeYa Wallet — República Dominicana)",
  "screens": [
    {
      "card": 1,
      "title": "Splash",
      "screenName": "app_splash",
      "screenType": "splash_screen",
      "subsection": "Inicio",
      "kind": "load",
      "priority": "Medium",
      "description": "Splash de la app (logo de PeYa Wallet) al abrir.",
      "buttons": []
    },
    {
      "card": 2,
      "title": "Home — puntos de navegación",
      "screenName": "wallet_home",
      "screenType": "home_screen",
      "subsection": "Home",
      "kind": "load",
      "priority": "High",
      "description": "Home de la Wallet con los accesos de navegación: perfil (Hola, María), Ver todos (Movimientos) y la barra inferior (Home / Menú).",
      "buttons": [
        {
          "buttonName": "profile",
          "x": 0.116,
          "y": 0.102,
          "description": "Abre el perfil del usuario ('Hola, María').",
          "priority": "Medium"
        },
        {
          "buttonName": "view_all_movements",
          "x": 0.828,
          "y": 0.401,
          "description": "Abre el listado completo de movimientos ('Ver todos').",
          "priority": "Medium"
        },
        {
          "buttonName": "av_tab_home",
          "x": 0.418,
          "y": 0.923,
          "description": "Tab Home de la barra de navegación.",
          "priority": "Low"
        },
        {
          "buttonName": "av_tab_menu",
          "x": 0.581,
          "y": 0.923,
          "description": "Tab Menú de la barra de navegación (abre el menú principal).",
          "priority": "Low"
        }
      ]
    },
    {
      "card": 3,
      "title": "Perfil",
      "screenName": "profile",
      "screenType": "menu_screen",
      "subsection": "Perfil",
      "kind": "load",
      "priority": "Medium",
      "description": "Perfil del usuario con accesos a Información personal, Datos de la cuenta, Seguridad e Información legal.",
      "buttons": [
        {
          "buttonName": "back",
          "x": 0.116,
          "y": 0.094,
          "description": "Vuelve a la Home.",
          "priority": "Low"
        },
        {
          "buttonName": "personal_info",
          "x": 0.885,
          "y": 0.235,
          "description": "Abre Información personal (nombre, domicilio, correo).",
          "priority": "Medium"
        },
        {
          "buttonName": "account_data",
          "x": 0.885,
          "y": 0.327,
          "description": "Abre Datos de la cuenta (número de cuenta, alias).",
          "priority": "Medium"
        },
        {
          "buttonName": "security",
          "x": 0.885,
          "y": 0.418,
          "description": "Abre Seguridad (contraseña y celular).",
          "priority": "Medium"
        },
        {
          "buttonName": "legal_info",
          "x": 0.885,
          "y": 0.511,
          "description": "Abre Información legal (términos y condiciones de uso).",
          "priority": "Low"
        }
      ]
    },
    {
      "card": 4,
      "title": "Menú principal",
      "screenName": "main_menu",
      "screenType": "menu_screen",
      "subsection": "Menú",
      "kind": "load",
      "priority": "Medium",
      "description": "Menú principal (tab Menú): Perfil, Movimientos, Préstamos, Centro de ayuda y Cerrar sesión.",
      "buttons": [
        {
          "buttonName": "menu_profile",
          "x": 0.857,
          "y": 0.24,
          "description": "Abre el Perfil.",
          "priority": "Medium"
        },
        {
          "buttonName": "menu_movements",
          "x": 0.857,
          "y": 0.319,
          "description": "Abre Movimientos.",
          "priority": "Medium"
        },
        {
          "buttonName": "menu_loans",
          "x": 0.857,
          "y": 0.398,
          "description": "Abre Préstamos.",
          "priority": "Medium"
        },
        {
          "buttonName": "menu_help_center",
          "x": 0.857,
          "y": 0.477,
          "description": "Abre el Centro de ayuda.",
          "priority": "Medium"
        },
        {
          "buttonName": "logout",
          "x": 0.857,
          "y": 0.576,
          "description": "Cierra la sesión ('Cerrar sesión').",
          "priority": "High"
        },
        {
          "buttonName": "av_tab_home",
          "x": 0.422,
          "y": 0.918,
          "description": "Tab Home de la barra de navegación.",
          "priority": "Low"
        },
        {
          "buttonName": "av_tab_menu",
          "x": 0.585,
          "y": 0.918,
          "description": "Tab Menú de la barra de navegación.",
          "priority": "Low"
        }
      ]
    },
    {
      "card": 5,
      "title": "Movimientos",
      "screenName": "movements_list",
      "screenType": "list_screen",
      "subsection": "Movimientos",
      "kind": "load",
      "priority": "Medium",
      "description": "Listado de movimientos al que se llega desde 'Ver todos' o desde el menú.",
      "buttons": [
        {
          "buttonName": "back",
          "x": 0.106,
          "y": 0.1,
          "description": "Vuelve a la pantalla anterior.",
          "priority": "Low"
        },
        {
          "buttonName": "search_movements",
          "x": 0.372,
          "y": 0.175,
          "description": "Toca el buscador de movimientos ('Buscar').",
          "priority": "Medium"
        },
        {
          "buttonName": "open_filters",
          "x": 0.732,
          "y": 0.175,
          "description": "Abre el bottom sheet de filtros.",
          "priority": "Medium"
        },
        {
          "buttonName": "download_movements",
          "x": 0.856,
          "y": 0.175,
          "description": "Descarga el listado de movimientos.",
          "priority": "Medium"
        },
        {
          "buttonName": "select_movement",
          "x": 0.138,
          "y": 0.259,
          "description": "Abre el detalle de un movimiento.",
          "priority": "Medium"
        }
      ]
    }
  ]
}
```
