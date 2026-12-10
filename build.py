"""Genera el sitio estático y la cola editorial a partir del catálogo."""
import json
import os
import shutil
from html import escape
from pathlib import Path
from urllib.parse import urlparse
from catalog import tools, markets, colombia_examples

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "dist"
BASE = (os.getenv("SITE_URL") or os.getenv("CF_PAGES_URL", "")).rstrip("/")
if BASE and (urlparse(BASE).scheme != "https" or not urlparse(BASE).hostname):
    raise ValueError("SITE_URL debe ser una URL pública HTTPS")
def settings_file(local, published):
    private = ROOT / local
    if not os.getenv("CF_PAGES") and private.exists():
        return private
    return ROOT / "publication" / published

offers = json.loads(settings_file("offers.local.json", "offers.json").read_text())
variants = json.loads(settings_file("factory.local.json", "tools.json").read_text())

def kind_of(key):
    return variants[key]["kind"] if key in variants else key

def countries(key):
    if key in variants:
        return variants[key]["markets"]
    return list(markets) if key in {"precio", "mesa"} else ["mx"]

from dataclasses import replace
for key, spec in variants.items():
    template = tools[spec["kind"]]
    tools[key] = replace(template, slug=key, title=spec["title"], question=spec["question"])

pages = []
drafts = []

def route(tool, market=None):
    market = market or countries(tool)[0]
    prefix = f"{market}/" if kind_of(tool) in {"precio", "mesa"} else ""
    return f"/reposteria/{prefix}{tools[tool].slug}/"

def card(key):
    item = tools[key]
    return f'<a class="card" href="{route(key)}"><h3>{escape(item.title)} ↗</h3><p>{escape(item.question)}</p></a>'

def page(path, title, description, body, script=""):
    canonical = f'<link rel="canonical" href="{escape(BASE+path)}">' if BASE else ""
    target = OUT / path.strip("/") / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · Oficio en Práctica</title><meta name="description" content="{escape(description)}">{canonical}<link rel="stylesheet" href="/assets/style.css">
<nav><a href="/">Oficio en Práctica</a><a href="/#herramientas">Herramientas</a></nav><main>{body}</main>
<footer>Oficio en Práctica <span>Repostería</span></footer>{script}</html>""", encoding="utf-8")
    pages.append(path)

def offer_block(key):
    url = offers.get(key)
    if not url:
        return ""
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != "go.hotmart.com":
        raise ValueError(f"Se esperaba un HotLink oficial en {key}")
    return f'<section class="offer"><h2>Sigue aprendiendo</h2><a href="{escape(url)}" rel="sponsored">Ver la formación en Hotmart ↗</a><small>Enlace de afiliación. Podemos recibir una comisión si compras el curso.</small></section>'

def calculator(key, market):
    item = tools[key]
    kind = kind_of(key)
    local = kind in {"precio", "mesa"}
    country, currency = markets[market]
    path = route(key, market)
    fields = []
    for name, label, value, low, high, step in item.fields:
        if market == "co":
            value = colombia_examples.get(name, value)
        value = variants.get(key, {}).get("defaults", {}).get(name, value)
        fields.append(f'<label>{label}<input required type="number" name="{name}" value="{value}" min="{low}" max="{high}" step="{step}"></label>')
    selector = ""
    if local:
        others = [m for m in countries(key) if m != market]
        selector = f"<p>{country} · {currency} " + " ".join(f'<a href="{route(key, m)}">Usar versión de {markets[m][0]}</a>' for m in others) + "</p>"
    title = item.question + (f" · {country}" if local else "")
    print_button = '<button type="button" id="print">Imprimir cotización</button>' if kind == "mesa" else ""
    body = f"""<p class="crumb"><a href="/">Repostería</a> / {escape(item.title)}</p><h1>{escape(item.question)}</h1><p>{item.description}</p>{selector}
<div class="work"><form data-kind="{kind}" data-currency="{currency}" data-locale="es-{market.upper()}"><h2>Datos del cálculo</h2>
<p>Modifica los valores de ejemplo.</p><div class="fields">{''.join(fields)}</div></form><aside><h2>Resultado</h2>
<div id="result" aria-live="polite"></div>{print_button}<noscript>Activa JavaScript para calcular.</noscript></aside></div>
{offer_block(path)}<section class="related"><h2>Otras herramientas</h2><div class="cards">{''.join(card(k) for k in tools if k != key)}</div></section>"""
    page(path, title, item.description, body, '<script src="/assets/calculator.js"></script>')
    drafts.append({"id": path.strip("/").replace("/", "-"), "title": title, "path": path,
                   "caption": f"{item.question} {item.description} Prueba la herramienta.",
                   "shots": [item.question, "Introduce los datos de un pedido de ejemplo.",
                             "Muestra el resultado y cambia una cantidad para comparar.", "Prueba la herramienta en el enlace del perfil."]})

def build():
    shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
    page("/", "Herramientas de repostería", "Calcula precios, porciones y cantidades para tus pedidos.",
         f"""<section class="hero"><div><p>Repostería en Práctica</p><h1>Las cuentas de tu obrador.</h1>
<p>Prepara una cotización, ajusta una receta y calcula las porciones de tu próximo pedido.</p><a class="cta" href="#herramientas">Ver herramientas ↓</a></div>
<img src="/assets/reposteria.jpg" alt="Cupcakes decorados con crema"></section><section id="herramientas"><h2>Herramientas de repostería</h2>
<div class="cards">{''.join(card(key) for key in tools)}</div></section>""")
    for key in tools:
        for market in countries(key):
            calculator(key, market)
    sitemap = OUT / "sitemap.xml"
    if BASE:
        sitemap.write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{escape(BASE+p)}</loc></url>' for p in pages) + '</urlset>')
    else:
        sitemap.unlink(missing_ok=True)
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n" + (f"Sitemap: {BASE}/sitemap.xml\n" if BASE else ""))
    if os.getenv("CF_PAGES"):
        (OUT / "404.html").write_text('<!doctype html><html lang="es"><title>Página no encontrada</title><h1>Página no encontrada</h1><a href="/">Abrir herramientas</a></html>')
        if os.getenv("CF_PAGES_BRANCH") != "main":
            (OUT / "_headers").write_text("/*\n  X-Robots-Tag: noindex\n")
            (OUT / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
        else:
            (OUT / "_headers").unlink(missing_ok=True)
    (ROOT / "queue.json").write_text(json.dumps(drafts, indent=2, ensure_ascii=False))
    print(f"{len(pages)} páginas y {len(drafts)} borradores.")

if __name__ == "__main__":
    build()
