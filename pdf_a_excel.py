#!/usr/bin/env python3
"""
Un solo comando: PDF (o imágenes) de un flujo de Figma -> Excel de tracking.

  python pdf_a_excel.py Transferencias.pdf
  python pdf_a_excel.py captura_canvas.png --nombre "Cierre de cuenta"
  python pdf_a_excel.py carpeta_con_capturas/ --owner "Equipo Fintech"

La API key se toma de config.json (la guarda la página web la primera vez) o de las variables
GEMINI_API_KEY / ANTHROPIC_API_KEY. El Excel queda al lado del archivo de entrada.
"""
import argparse, os, shutil, sys, tempfile

import pipeline


def main():
    ap = argparse.ArgumentParser(description="PDF o imágenes de Figma -> Excel de tracking")
    ap.add_argument("entrada", help="PDF, imagen (png/jpg) o carpeta con capturas")
    ap.add_argument("--nombre", help="Nombre del flujo / solapa (por defecto: el nombre del archivo)")
    ap.add_argument("--section", help="Valor del parámetro section (por defecto: igual al nombre)")
    ap.add_argument("--owner", help="Owner en AVO (por defecto: el de config.json)")
    ap.add_argument("--modelo", choices=["gemini", "anthropic"], help="Por defecto: el que tenga API key")
    ap.add_argument("--api-key", help="API key (si no está en config.json ni en variables de entorno)")
    ap.add_argument("--pedido", default="", help="Pedido adicional para el modelo (opcional)")
    ap.add_argument("--guardar-clave", action="store_true", help="Guarda --modelo y --api-key en config.json")
    a = ap.parse_args()

    if a.guardar_clave and a.api_key:
        pipeline.save_config(provider=a.modelo or "gemini", api_key=a.api_key)
    job = tempfile.mkdtemp(prefix="tracking_")
    try:
        xlsx = pipeline.run_auto(a.entrada, job, tab=a.nombre, section=a.section, owner=a.owner,
                                 provider=a.modelo, api_key=a.api_key, extra=a.pedido)
        dest_dir = a.entrada if os.path.isdir(a.entrada) else os.path.dirname(os.path.abspath(a.entrada))
        dest = os.path.join(dest_dir, os.path.basename(xlsx))
        shutil.copy(xlsx, dest)
        print(f"\nListo: {dest}")
    except Exception as e:
        print(f"\nNo se pudo generar el Excel: {e}\n(archivos de trabajo en {job})", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
