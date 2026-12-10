"""Servidor de administración privado, disponible en la interfaz de loopback."""
import csv
import io
import json
import os
import re
import secrets
import subprocess
import sys
import threading
import unicodedata
from datetime import datetime
from functools import partial
from html import escape as e
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from catalog import markets, tools

ROOT = Path(__file__).resolve().parent
SITE = ROOT / "dist"
STATE = ROOT / "factory.local.json"
OFFERS = ROOT / "offers.local.json"
HISTORY = ROOT / "factory-history.local.json"
TOKEN = secrets.token_urlsafe(32)
LOCK = threading.Lock()
AUTO = ROOT / "factory-auto.local.json"
TRAFFIC = ROOT / "factory-traffic.local.json"
QUERY_IDEAS = ROOT / "factory-ideas.local.json"
SEEDS = [
    ("precio", "Precio de una docena de cupcakes", "¿Cuánto cobrar por 12 cupcakes?", {"units": 12}),
    ("mesa", "Mesa de postres para una boda", "¿Cómo cotizar una mesa para 80 invitados?", {"people": 80}),
    ("molde", "Receta de 20 a 26 centímetros", "¿Cuánto ingrediente necesita un molde de 26 cm?", {"old": 20, "new": 26}),
    ("porciones", "Raciones de una tarta de 28 cm", "¿Cuántas personas comen de una tarta de 28 cm?", {"diam": 28}),
]

def read(path, fallback):
    if not path.exists() and path in (STATE, OFFERS):
        path = ROOT / "publication" / ("tools.json" if path == STATE else "offers.json")
    return json.loads(path.read_text()) if path.exists() else fallback

def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    tmp.replace(path)

def slug(title):
    clean = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub("[^a-z0-9]+", "-", clean.lower()).strip("-")

def build():
    subprocess.run([sys.executable, str(ROOT / "build.py")], check=True, capture_output=True)

def update(path, data):
    previous = read(path, {})
    save(path, data)
    try:
        build()
    except Exception:
        save(path, previous)
        build()
        raise

def form(action, inner, hidden=None):
    fields = {"token": TOKEN, **(hidden or {})}
    inputs = "".join(f'<input type="hidden" name="{k}" value="{e(v)}">' for k, v in fields.items())
    return f'<form method="post" action="/admin/{action}">{inputs}{inner}</form>'

def metrics():
    return read(TRAFFIC, {})

def ideas():
    return SEEDS + read(QUERY_IDEAS, [])

def import_queries(reader, query_col, clicks_col):
    patterns = [
        ("precio", r"(\d+)\s+cupcakes?\b", "units", "Precio de {n} cupcakes", "¿Cuánto cobrar por {n} cupcakes?"),
        ("mesa", r"(\d+)\s+invitados?\b", "people", "Mesa para {n} invitados", "¿Cómo cotizar postres para {n} invitados?"),
        ("porciones", r"(?:molde|tarta|torta|pastel).*?(\d+)\s*cm\b", "diam", "Porciones de un molde de {n} cm", "¿Cuántas porciones salen de un molde de {n} cm?"),
    ]
    extra = read(QUERY_IDEAS, [])
    known = {slug(idea[1]) for idea in ideas()}
    found = []
    for row in reader:
        query = (row[query_col] or "").lower()
        for kind, pattern, field, title, question in patterns:
            match = re.search(pattern, query)
            if match:
                n = int(match.group(1))
                if 1 <= n <= (200 if kind == "porciones" else 100000):
                    found.append((int(row[clicks_col]), [kind,title.format(n=n),question.format(n=n),{field:n}]))
                break
    added = 0
    for _, idea in sorted(found, key=lambda pair: -pair[0]):
        key = slug(idea[1])
        if key not in known:
            extra.append(idea)
            known.add(key)
            added += 1
    save(QUERY_IDEAS,extra)
    return f"Consultas analizadas · {added} ideas nuevas para la cola."

def candidates():
    existing = read(STATE,{})
    traffic = metrics()
    queue = read(ROOT/"queue.json",[])
    scores = dict.fromkeys(tools,0)
    for row in queue:
        last = row["path"].strip("/").split("/")[-1]
        kind = existing.get(last,{}).get("kind") or next((k for k,t in tools.items() if t.slug == last),None)
        if kind in scores:
            scores[kind] += traffic.get(row["path"],0)
    return sorted((i for i, idea in enumerate(ideas()) if slug(idea[1]) not in existing),
                  key=lambda i: -scores[ideas()[i][0]])

def batch():
    pending = candidates()
    if not pending:
        return "Cola inicial completada."
    specs = read(STATE,{})
    for i in pending[:2]:
        kind,title,question,defaults = ideas()[i]
        specs[slug(title)] = dict(kind=kind,title=title,question=question,defaults=defaults,
            markets=list(markets) if kind in {"precio","mesa"} else ["mx"])
    update(STATE,specs)
    return f"Lote generado · {min(len(pending),2)} ideas con páginas y guiones."

def record(message):
    entries = read(HISTORY, [])
    save(HISTORY, (entries + [datetime.now().astimezone().strftime("%d/%m %H:%M %Z")+" · "+message])[-100:])

def schedule():
    while True:
        threading.Event().wait(60)
        with LOCK:
            if read(AUTO,False):
                try:
                    record(batch())
                    if not candidates():
                        save(AUTO,False)
                except Exception:
                    save(AUTO,False)
                    record("Automatización pausada por un error de generación.")

def dashboard(message):
    queue = read(ROOT / "queue.json", [])
    history = read(HISTORY, [])
    variants = read(STATE, {})
    offers = read(OFFERS, {})
    videos = sum((SITE / "reels" / (q["id"]+".mp4")).exists() for q in queue)
    options = "".join(f'<option value="{k}">{v.title}</option>' for k, v in tools.items())
    country = '<label>Destino<select name="market"><option value="all">México y Colombia</option><option value="mx">México</option><option value="co">Colombia</option></select></label>'
    creator = form("create", f'<label>Plantilla de cálculo<select name="kind">{options}</select></label><label>Nombre de la herramienta<input required maxlength="80" name="title"></label><label>Pregunta que resuelve<input required maxlength="160" name="question"></label>{country}<small>Las herramientas de moldes y porciones comparten una versión en español.</small><p><button>Crear herramienta y guion</button></p>')
    pending = candidates()
    idea_rows = "".join(f'<div class="row"><span>{e(ideas()[i][1])}</span>{form("idea", "<button class=plain>Generar</button>", {"id":str(i)})}</div>' for i in pending)
    rows = []
    for q in queue:
        path, ident = q["path"], q["id"]
        mp4 = f"/reels/{ident}.mp4"
        clip = f'<video controls preload="none" src="{mp4}"></video>' if (SITE / mp4[1:]).exists() else ""
        offer = form("offer", f'<label>HotLink de esta página<input type="url" name="url" value="{e(offers.get(path,""))}" placeholder="https://go.hotmart.com/…"></label><button class="plain">Guardar oferta</button>', {"id":ident})
        social = form("social", '<label>URL pública del vídeo terminado<input type="url" required name="url"></label><button>Guardar borrador en Zernio</button>', {"id":ident})
        region = next((name for code,(name,_) in markets.items() if f"/{code}/" in path), "Todos los países")
        shots = "".join(f"<li>{e(s)}</li>" for s in q["shots"])
        rows.append(f'<details><summary>{e(q["title"])} <small>· {region}</small></summary><p><a href="{e(path)}">Abrir herramienta ↗</a></p>{offer}<h3>Guion para redes</h3><ol class="list">{shots}</ol>{clip}{form("video","<button>Generar vídeo vertical</button>",{"id":ident})}{social}</details>')
    log = "".join(f'<li>{e(line)}</li>' for line in history[-8:][::-1]) or "<li>Todavía no hay operaciones registradas.</li>"
    note = f'<p class="notice" role="status">{e(message)}</p>' if message else ""
    active = read(AUTO,False)
    toggle = "Pausar automatización" if active else "Activar automatización"
    actions = form("batch","<button>Generar siguiente lote</button>") + form("auto",f'<button class="plain">{toggle}</button>', {"active":"0" if active else "1"})
    automation = f'<section class="box"><h2>Producción por lotes</h2><p>{len(pending)} ideas pendientes · Hasta dos por minuto con el panel en ejecución. Se priorizan las plantillas con más clics importados.</p><div class="actions">{actions}</div></section>'
    traffic_form = form("traffic", '<label>CSV de páginas o consultas de Search Console<textarea required name="csv" rows="4" style="width:100%" placeholder="Página,Clics"></textarea></label><button>Importar clics</button>')
    traffic_section = f'<details><summary>Tráfico de búsqueda · {sum(metrics().values())} clics importados</summary>{traffic_form}</details>'
    return f"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Administración · Oficio en Práctica</title><link rel="stylesheet" href="/admin/style.css"><header><b>Oficio en Práctica</b><a href="/">Ver web ↗</a></header><main><div class="top"><h1>Panel de la fábrica</h1>{form("build","<button>Regenerar catálogo</button>")}</div>{note}<div class="stats"><div class="stat"><b>{len(queue)}</b>Herramientas por mercado</div><div class="stat"><b>{len(queue)}</b>Guiones</div><div class="stat"><b>{videos}</b>Vídeos generados</div></div>{automation}{traffic_section}<div class="columns"><section class="box"><h2>Nueva herramienta</h2>{creator}<h2>Ideas disponibles</h2>{idea_rows or 'Todas las ideas iniciales están generadas.'}</section><section><h2>Catálogo y producción</h2>{''.join(rows)}</section></div><section class="box"><h2>Actividad reciente</h2><ul>{log}</ul></section></main></html>"""

class Handler(SimpleHTTPRequestHandler):
    def trusted(self):
        return self.headers.get("Host") in {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}

    def send_content(self, content, mime):
        data = content.encode()
        self.send_response(200)
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self.trusted():
            return self.send_error(403)
        target = urlsplit(self.path)
        if target.path.rstrip("/") == "/admin":
            return self.send_content(dashboard(parse_qs(target.query).get("msg", [""])[0]), "text/html")
        if target.path == "/admin/style.css":
            return self.send_content((ROOT/"admin.css").read_text(), "text/css")
        super().do_GET()

    def list_directory(self, path):
        return self.send_error(404)

    def do_POST(self):
        if not self.trusted() or self.headers.get("Origin", "http://"+self.headers["Host"]) != "http://"+self.headers["Host"]:
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size < 1000000:
                return self.send_error(413)
            data = {k:v[0].strip() for k,v in parse_qs(self.rfile.read(size).decode(), keep_blank_values=True).items()}
            if not secrets.compare_digest(data.get("token","").encode(), TOKEN.encode()):
                return self.send_error(403)
            with LOCK:
                msg = self.operate(data)
                record(msg)
        except (ValueError, KeyError) as err:
            msg = "Revisa los datos. " + str(err)
        except (OSError, RuntimeError, subprocess.SubprocessError, ImportError) as err:
            self.log_error("Operación fallida: %s", type(err).__name__)
            msg = "Falló la operación. Comprueba las dependencias, la configuración y las conexiones."
        self.send_response(303)
        self.send_header("Location", "/admin/?"+urlencode({"msg":msg}))
        self.end_headers()

    def operate(self, data):
        if self.path == "/admin/batch":
            return batch()
        if self.path == "/admin/auto":
            enabled = data.get("active") == "1"
            if enabled and not candidates():
                raise ValueError("Todas las ideas disponibles ya se generaron.")
            save(AUTO,enabled)
            return "Automatización activada." if enabled else "Automatización pausada."
        if self.path == "/admin/traffic":
            raw = data["csv"].lstrip("\ufeff")
            delimiter = ";" if ";" in raw.partition("\n")[0] else ","
            reader = csv.DictReader(io.StringIO(raw), delimiter=delimiter)
            headers = {h.lower().strip(): h for h in reader.fieldnames or []}
            path_col = next((headers[h] for h in ("página","páginas principales","top pages","page","url") if h in headers), None)
            clicks_col = headers.get("clics") or headers.get("clicks")
            query_col = next((headers[h] for h in ("consulta","consultas principales","top queries","query") if h in headers), None)
            if query_col and clicks_col:
                return import_queries(reader,query_col,clicks_col)
            if not path_col or not clicks_col:
                raise ValueError("Faltan las columnas Página y Clics.")
            paths = {q["path"] for q in read(ROOT/"queue.json",[])}
            counts = {}
            for row in reader:
                path = urlsplit(row[path_col] or "").path.rstrip("/")+"/"
                if path in paths:
                    count = int(row[clicks_col])
                    if count < 0:
                        raise ValueError("Número de clics negativo.")
                    counts[path] = counts.get(path,0)+count
            if not counts:
                raise ValueError("El CSV no contiene rutas del catálogo.")
            save(TRAFFIC,counts)
            return f"Tráfico actualizado · {len(counts)} páginas."
        if self.path == "/admin/build":
            build()
            return "Catálogo y guiones regenerados."
        if self.path in {"/admin/idea", "/admin/create"}:
            defaults = {}
            market = data.get("market", "all")
            if self.path == "/admin/idea":
                i = int(data["id"])
                if i not in range(len(ideas())):
                    raise ValueError("Idea desconocida.")
                kind, title, question, defaults = ideas()[i]
            else:
                kind,title,question = data["kind"],data["title"],data["question"]
            if kind not in tools or market not in {"all",*markets} or not 1 <= len(title) <= 80 or not 1 <= len(question) <= 160:
                raise ValueError("Verifica la plantilla, el mercado y el título.")
            key = slug(title)
            specs = read(STATE, {})
            if not key or key in {*specs,*tools,*(t.slug for t in tools.values())}:
                raise ValueError("El nombre ya existe o no produce una ruta válida.")
            countries = list(markets) if market == "all" else [market]
            specs[key] = dict(kind=kind, title=title, question=question, defaults=defaults,
                              markets=countries if kind in {"precio","mesa"} else ["mx"])
            update(STATE,specs)
            return "Generación completada · "+title
        q = next((q for q in read(ROOT/"queue.json",[]) if q["id"] == data.get("id")),None)
        if not q:
            raise ValueError("Herramienta desconocida.")
        if self.path == "/admin/offer":
            offers = read(OFFERS,{})
            url = data["url"]
            if url and (urlsplit(url).scheme, urlsplit(url).netloc) != ("https","go.hotmart.com"):
                raise ValueError("Indica un HotLink HTTPS de go.hotmart.com.")
            if url:
                offers[q["path"]] = url
            else:
                offers.pop(q["path"],None)
            update(OFFERS, offers)
            return "Oferta actualizada · "+q["title"]
        if self.path == "/admin/video":
            from reel import render
            render(f"http://127.0.0.1:{self.server.server_port}"+q["path"], SITE/"reels"/(q["id"]+".mp4"))
            return "Vídeo vertical generado · "+q["title"]
        if self.path == "/admin/social":
            if not os.getenv("ZERNIO_API_KEY") or not any(os.getenv("ZERNIO_"+p+"_ID") for p in ("INSTAGRAM","YOUTUBE")):
                raise ValueError("Configura la clave de Zernio y una cuenta social conectada.")
            subprocess.run([sys.executable,str(ROOT/"social.py"),q["id"],"--video",data["url"],"--draft"],check=True,capture_output=True,timeout=45)
            return "Borrador guardado en Zernio · "+q["title"]
        raise ValueError("Acción desconocida.")

if __name__ == "__main__":
    build()
    server = ThreadingHTTPServer(("127.0.0.1", int(os.getenv("ADMIN_PORT","3001"))),partial(Handler,directory=str(SITE)))
    print(f"Panel privado: http://127.0.0.1:{server.server_port}/admin/",flush=True)
    threading.Thread(target=schedule,daemon=True).start()
    server.serve_forever()
