# Figma Tracking: PDF a Excel (Catálogo de Eventos + AVO / DQD)

Herramienta automática para transformar flujos de diseño de Figma (**PDF**, **capturas del canvas** o **capturas sueltas**) en un archivo **Excel (`.xlsx`)** profesional con el catálogo de tracking completo, screenshots con botones numerados y la tabla estructurada para **AVO** y **Data Quality Dashboard (DQD)**.

---

## 🚀 Características principales

1. **Catálogo visual interactivo:**
   - Detecta y recorta automáticamente cada pantalla del flujo a partir del PDF o imagen.
   - Analiza los botones e interacciones mediante modelos de visión por IA.
   - Dibuja sobre cada pantalla números/insignias de alto contraste (`.loaded` en morado, `.opened` en ámbar, `button.clicked` en azul).
   - Genera las tablas con parámetros, descripciones, tipos de pantalla, secciones y prioridades (*High*, *Medium*, *Low*).

2. **Tabla AVO - DQD (18 columnas estándar):**
   - Estructura exacta requerida para documentar en AVO y validar con consultas BigQuery / DQD.
   - Generación automática de expresiones regulares (`regex`) validadas para cada propiedad.

3. **Múltiples formas de uso:**
   - **Interfaz Web (Arrastrar y Soltar):** Arrastrás el PDF en tu navegador y el Excel se descarga solo.
   - **Línea de comandos (CLI):** Ejecutable en un solo comando para pipelines o automatizaciones.
   - **Integración con Gemini CLI:** Puede funcionar sin necesidad de API keys adicionales usando la cuenta corporativa ya autenticada en tu máquina.

---

## 📋 Requisitos previos

- **Python 3.10 o superior**
- **Poppler** (necesario para procesar y recortar archivos PDF):
  - **macOS:**
    ```bash
    brew install poppler
    ```
  - **Linux (Ubuntu/Debian):**
    ```bash
    sudo apt install poppler-utils
    ```
  - **Windows:**
    Descarga "poppler for Windows", descomprímelo y agrega la carpeta `bin` a tu variable de entorno `PATH`.

---

## 🛠️ Instalación rápida

1. **Clonar el repositorio:**
   ```bash
   git clone <url-del-repositorio>
   cd tracking-pdf-a-excel
   ```

2. **Crear y activar el entorno virtual:**
   - **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     pip install -r requirements.txt
     ```
   - **Windows:**
     ```cmd
     python -m venv .venv
     .venv\Scripts\activate
     pip install -r requirements.txt
     ```

---

## 💻 Modos de uso

### Opción 1: Interfaz Web (Recomendado)

Inicia el servidor local:
- **macOS / Linux:**
  ```bash
  bash iniciar_mac_linux.sh
  ```
  *(o directamente: `.venv/bin/python app.py`)*

- **Windows:**
  Doble clic en `iniciar_windows.bat`.

Se abrirá automáticamente tu navegador en **`http://localhost:5050`**:
1. Arrastra y suelta tu archivo PDF (o imágenes de las pantallas) en la zona designada.
2. El sistema recortará las pantallas, leerá los elementos y dibujará los números.
3. El archivo Excel se descargará automáticamente al terminar.
4. *(Opcional)* Abajo cuentas con una sección de vista previa donde puedes ajustar nombres o coordenadas en `spec.json` y regenerar el Excel al instante.

---

### Opción 2: Línea de comandos (CLI)

Puedes ejecutar el procesamiento directo desde la consola:

```bash
# Con un PDF de Figma:
.venv/bin/python pdf_a_excel.py "Flujo.pdf"

# Con una captura completa del canvas:
.venv/bin/python pdf_a_excel.py canvas.png --nombre "Cierre de cuenta"

# Con una carpeta que contenga las capturas individuales:
.venv/bin/python pdf_a_excel.py capturas/ --owner "Equipo Fintech"
```

El archivo Excel generado quedará ubicado en la misma carpeta junto al archivo de entrada.

---

### Opción 3: Modo manual / granular

Si deseas inspeccionar y ajustar cada paso del pipeline de forma independiente:

1. **Detectar y recortar pantallas:**
   ```bash
   python tracking_kit.py detect flujo.pdf trabajo_flujo
   ```
2. **Generar y revisar vistas previas:**
   ```bash
   python tracking_kit.py preview trabajo_flujo trabajo_flujo/spec.json
   ```
3. **Compilar el Excel final:**
   ```bash
   python tracking_kit.py build trabajo_flujo trabajo_flujo/spec.json Tracking_Flujo.xlsx
   ```

---

## ⚙️ Configuración de Proveedor de IA

La aplicación admite tres formas de lectura de pantallas:

1. **Gemini CLI (predeterminado):**
   Utiliza la sesión activa de Gemini CLI en tu computadora. No requiere configurar ninguna API key adicional.
2. **Google Gemini API:**
   Configura tu API key desde la interfaz web o mediante la variable de entorno `GEMINI_API_KEY`.
3. **Anthropic Claude API:**
   Configura tu API key desde la interfaz web o mediante la variable de entorno `ANTHROPIC_API_KEY`.

Las preferencias se almacenan localmente en `config.json` (ignorado por Git para proteger credenciales).

---

## 📂 Estructura del proyecto

```text
├── app.py                      # Aplicación web local Flask (puerto 5050)
├── pipeline.py                 # Orquestador del flujo: recorte -> IA -> revisión -> Excel
├── tracking_kit.py             # Motor: recorta pantallas, dibuja marcadores y crea el Excel
├── pdf_a_excel.py              # CLI para ejecución en un solo comando
├── iniciar_mac_linux.sh        # Script de inicio rápido para macOS/Linux
├── iniciar_windows.bat         # Script de inicio rápido para Windows
├── requirements.txt            # Dependencias de Python
├── COMO_ARMAR_EXCEL_TRACKING.md# Guía detallada y reglas de tracking
├── ejemplos/                   # Ejemplos de spec.json (Navegación y Errores genéricos)
└── README.md                   # Documentación principal
```

---

## 📄 Licencia

Uso interno para equipos de Producto, Diseño y Data.
