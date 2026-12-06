#!/usr/bin/env python3
"""
Página web local: arrastrás el PDF (o imágenes) de un flujo de Figma y se descarga el Excel de tracking.

Correr:  python app.py      y abrir  http://localhost:5050
"""
import os, re, json, uuid, glob, threading, traceback

from flask import Flask, request, redirect, url_for, send_from_directory, render_template_string, abort, jsonify

import pipeline

BASE = os.path.dirname(os.path.abspath(__file__))
JOBS = os.path.join(BASE, "jobs")
os.makedirs(JOBS, exist_ok=True)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 300 * 1024 * 1024
PROGRESS = {}          # job -> {"step": str, "done": bool, "xlsx": str|None, "error": str|None}


def job_dir(job):
    if not re.fullmatch(r"[a-f0-9]{12}", job): abort(404)
    d = os.path.join(JOBS, job)
    if not os.path.isdir(d): abort(404)
    return d


def worker(job, src, tab, section, owner, extra):
    d = os.path.join(JOBS, job)
    log = lambda m: PROGRESS[job].update(step=m)
    try:
        xlsx = pipeline.run_auto(src, d, tab=tab or None, section=section or None, owner=owner, extra=extra, log=log)
        PROGRESS[job].update(done=True, xlsx=os.path.basename(xlsx), step="Listo")
    except Exception as e:
        PROGRESS[job].update(done=True, error=f"{e}", detail=traceback.format_exc(limit=3))


PAGE = """<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Figma → Excel de tracking</title>
<style>
 *{box-sizing:border-box} body{font-family:system-ui,Arial,sans-serif;max-width:1100px;margin:32px auto;padding:0 20px;color:#1f2a44}
 h1{color:#d6002a;margin-bottom:4px} .sub{color:#6b7280;margin-top:0}
 .card{border:1px solid #e3e6ec;border-radius:12px;padding:20px;margin:16px 0;background:#fff}
 #drop{border:3px dashed #d6002a;border-radius:16px;padding:70px 20px;text-align:center;cursor:pointer;background:#fff7f8;transition:.15s}
 #drop.over{background:#ffe5ea} #drop h2{margin:0 0 8px} #drop p{margin:0;color:#6b7280}
 label{display:block;font-weight:600;margin:10px 0 4px} input[type=text],input[type=password],select,textarea{width:100%;padding:8px;border:1px solid #cfd5df;border-radius:8px;font:inherit}
 textarea{font-family:Consolas,monospace;font-size:12px;height:380px}
 button,.btn{background:#d6002a;color:#fff;border:0;border-radius:8px;padding:10px 18px;font-weight:600;cursor:pointer;text-decoration:none;display:inline-block;margin-top:12px}
 .btn.sec{background:#1f2a44} .row{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px}
 .err{background:#fde8e8;border:1px solid #f5b5b5;padding:12px;border-radius:8px;white-space:pre-wrap}
 .ok{background:#e7f6ec;border:1px solid #b5e0c2;padding:14px;border-radius:8px}
 .spin{display:inline-block;width:18px;height:18px;border:3px solid #f3c2cc;border-top-color:#d6002a;border-radius:50%;animation:s 1s linear infinite;vertical-align:middle;margin-right:8px}
 @keyframes s{to{transform:rotate(360deg)}} img{max-width:100%;border:1px solid #e3e6ec;border-radius:8px;margin:8px 0} small{color:#6b7280}
 details summary{cursor:pointer;color:#1f2a44;font-weight:600}
</style></head><body>
<h1>Figma → Excel de tracking</h1>
<p class="sub">Arrastrá el PDF (o las imágenes) del flujo. Se arma solo: pantallas, eventos, botones numerados, regex y tabla AVO - DQD.</p>

{% if page == 'home' %}
 {% if not has_key %}
 <form class="card" method="post" action="{{ url_for('setkey') }}">
  <b>Primera vez:</b> elegí qué modelo lee las pantallas. Si tenés Gemini CLI con la cuenta de tu empresa, elegí esa opción y no hace falta API key. Se guarda en esta computadora (config.json).
  <div class="row"><div><label>Modelo</label><select name="provider"><option value="gemini-cli">Gemini CLI (mi cuenta de la empresa, sin API key)</option><option value="gemini">Gemini con API key</option><option value="anthropic">Claude con API key</option></select></div>
  <div><label>API key <small>(vacía si usás Gemini CLI)</small></label><input type="password" name="api_key"></div>
  <div><label>Owner por defecto</label><input type="text" name="owner" value="{{ owner }}"></div></div>
  <button>Guardar</button>
 </form>
 {% endif %}
 <form id="f" method="post" action="{{ url_for('run') }}" enctype="multipart/form-data">
  <div id="drop"><h2>Soltá acá el PDF o las imágenes</h2><p>o hacé clic para elegirlos · PDF de Figma, captura del canvas o varias capturas</p></div>
  <input id="file" type="file" name="pdf" accept="application/pdf,image/png,image/jpeg,image/webp" multiple hidden>
  <details class="card"><summary>Opciones (opcional)</summary>
   <div class="row">
    <div><label>Nombre del flujo <small>(por defecto, el del archivo)</small></label><input type="text" name="tab"></div>
    <div><label>section <small>(por defecto, igual al nombre)</small></label><input type="text" name="section"></div>
    <div><label>Owner</label><input type="text" name="owner" value="{{ owner }}"></div>
   </div>
   <label>Pedido adicional para el modelo</label><input type="text" name="extra" placeholder="Ej.: agregar recipientType en la pantalla de monto">
   <p><small>Modelo configurado: {{ provider or 'ninguno' }} · <a href="{{ url_for('forget') }}">cambiar</a></small></p>
  </details>
 </form>
 <script>
  const d=document.getElementById('drop'), f=document.getElementById('file'), form=document.getElementById('f');
  const go=()=>{ if(f.files.length){ d.innerHTML='<h2><span class="spin"></span>Subiendo…</h2>'; form.submit(); } };
  d.onclick=()=>f.click(); f.onchange=go;
  ['dragenter','dragover'].forEach(e=>d.addEventListener(e,ev=>{ev.preventDefault();d.classList.add('over')}));
  ['dragleave','drop'].forEach(e=>d.addEventListener(e,ev=>{ev.preventDefault();d.classList.remove('over')}));
  d.addEventListener('drop',ev=>{ f.files=ev.dataTransfer.files; go(); });
 </script>
{% else %}
 <div id="status" class="card"><span class="spin"></span><b id="step">Procesando…</b><br><small>Tarda 1–3 minutos. No cierres esta pestaña.</small></div>
 <div id="result"></div>
 <script>
  const job="{{ job }}";
  async function poll(){
    const r=await fetch("{{ url_for('status', job=job) }}"); const s=await r.json();
    if(!s.done){ document.getElementById('step').textContent=s.step||'Procesando…'; return setTimeout(poll,2000); }
    if(s.xlsx){
      document.getElementById('status').outerHTML='<div class="ok">Listo: <b>'+s.n_screens+'</b> pantallas y <b>'+s.n_buttons+'</b> botones. '+
        'La descarga empieza sola. <a class="btn" href="'+s.url+'">Descargar '+s.xlsx+'</a> <a class="btn sec" href="{{ url_for('home') }}">Otro flujo</a></div>';
      window.location.href=s.url;
    } else {
      document.getElementById('status').outerHTML='<div class="err"><b>No se pudo generar:</b> '+s.error+'</div>';
    }
    document.getElementById('result').innerHTML=s.review_html||'';
  }
  poll();
 </script>
{% endif %}
</body></html>"""

REVIEW = """<details class="card"><summary>Ver la vista previa / corregir a mano (opcional)</summary>
 {% for p in previews %}<img src="{{ url_for('file', job=job, name=p) }}">{% endfor %}
 <form method="post" action="{{ url_for('update', job=job) }}">
  <label>spec.json <small>(corregí nombres o x / y y tocá Regenerar)</small></label>
  <textarea name="spec">{{ spec }}</textarea><button>Regenerar Excel</button>
 </form></details>"""


@app.route("/")
def home():
    cfg = pipeline.load_config()
    return render_template_string(PAGE, page="home", has_key=(bool(cfg["api_key"]) and cfg.get("provider") in ("gemini", "anthropic")) or cfg.get("provider") == "gemini-cli", owner=cfg.get("owner", ""),
                                  provider=cfg.get("provider"))


@app.route("/setkey", methods=["POST"])
def setkey():
    pipeline.save_config(provider=request.form.get("provider", "gemini"), api_key=request.form.get("api_key", "").strip(),
                         owner=request.form.get("owner", "").strip())
    return redirect(url_for("home"))


@app.route("/forget")
def forget():
    pipeline.save_config(api_key="", provider="none")
    return redirect(url_for("home"))


@app.route("/run", methods=["POST"])
def run():
    ups = [f for f in request.files.getlist("pdf") if f and f.filename]
    if not ups: return redirect(url_for("home"))
    job = uuid.uuid4().hex[:12]; d = os.path.join(JOBS, job); os.makedirs(d)
    if len(ups) == 1:
        ext = os.path.splitext(ups[0].filename)[1].lower() or ".pdf"
        src = os.path.join(d, re.sub(r"[^\w.\-]", "_", os.path.splitext(ups[0].filename)[0]) + ext); ups[0].save(src)
    else:
        src = os.path.join(d, "capturas"); os.makedirs(src)
        for k, f in enumerate(ups, 1):
            f.save(os.path.join(src, f"{k:02d}_" + re.sub(r"[^A-Za-z0-9._-]", "_", f.filename)))
    tab = request.form.get("tab", "").strip() or (pipeline.tab_from_filename(ups[0].filename) if len(ups) == 1 else "Flujo")
    PROGRESS[job] = {"step": "Empezando…", "done": False, "xlsx": None, "error": None}
    threading.Thread(target=worker, daemon=True,
                     args=(job, src, tab, request.form.get("section", "").strip(),
                           request.form.get("owner", pipeline.load_config().get("owner", "")).strip(),
                           request.form.get("extra", "").strip())).start()
    return redirect(url_for("show", job=job))


@app.route("/job/<job>")
def show(job):
    job_dir(job)
    return render_template_string(PAGE, page="job", job=job)


@app.route("/job/<job>/status")
def status(job):
    d = job_dir(job)
    p = dict(PROGRESS.get(job) or {"done": True, "xlsx": (os.path.basename(x[0]) if (x := glob.glob(os.path.join(d, "Tracking_*.xlsx"))) else None),
                                    "error": None if glob.glob(os.path.join(d, "Tracking_*.xlsx")) else "Trabajo no encontrado."})
    if p.get("done"):
        spec_path = os.path.join(d, "spec.json")
        spec_txt = open(spec_path, encoding="utf-8").read() if os.path.exists(spec_path) else ""
        try:
            spec = json.loads(spec_txt)
            p["n_screens"] = len(spec["screens"]); p["n_buttons"] = sum(len(s.get("buttons", [])) for s in spec["screens"])
        except Exception:
            p["n_screens"] = p["n_buttons"] = 0
        if p.get("xlsx"): p["url"] = url_for("file", job=job, name=p["xlsx"])
        previews = [os.path.basename(x) for x in sorted(glob.glob(os.path.join(d, "preview_sheet*.png")))] or \
                   [os.path.basename(x) for x in sorted(glob.glob(os.path.join(d, "sheet*.png")))]
        if spec_txt:
            p["review_html"] = render_template_string(REVIEW, job=job, previews=previews, spec=spec_txt)
    return jsonify(p)


@app.route("/job/<job>/update", methods=["POST"])
def update(job):
    d = job_dir(job)
    try:
        spec = json.loads(request.form["spec"])
        json.dump(spec, open(os.path.join(d, "spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        xlsx = pipeline.build_excel(d)
        PROGRESS[job] = {"step": "Listo", "done": True, "xlsx": os.path.basename(xlsx), "error": None}
    except Exception as e:
        PROGRESS[job] = {"step": "", "done": True, "xlsx": None, "error": f"spec.json inválido o error al armar: {e}"}
    return redirect(url_for("show", job=job))


@app.route("/job/<job>/f/<path:name>")
def file(job, name):
    d = job_dir(job)
    if "/" in name or ".." in name: abort(404)
    return send_from_directory(d, name, as_attachment=name.endswith(".xlsx"))


def find_free_port(preferred=5050):
    import socket
    for p in [preferred, 5051, 8080, 8081, 3000]:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    return preferred


if __name__ == "__main__":
    env_port = os.getenv("PORT")
    port = int(env_port) if env_port else find_free_port(5050)
    print(f"\n  Abrí http://localhost:{port} en el navegador\n")
    if os.getenv("NO_BROWSER") != "1":
        threading.Timer(1.5, lambda: __import__("webbrowser").open(f"http://localhost:{port}")).start()
    app.run(host="127.0.0.1", port=port, debug=False)
