"""Prepara o guarda un borrador de vídeo en Zernio API v2."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("id", help="Identificador de queue.json")
parser.add_argument("--video", required=True, help="URL pública del vídeo vertical terminado")
parser.add_argument("--draft", action="store_true", help="Guardar en Zernio")
args = parser.parse_args()
queue = json.loads(Path(__file__).with_name("queue.json").read_text())
entry = next((row for row in queue if row["id"] == args.id), None)
if entry is None:
    parser.error("Identificador de borrador desconocido")
if urlparse(args.video).scheme != "https" or not urlparse(args.video).hostname:
    parser.error("El vídeo necesita una URL HTTPS")
accounts = []
for platform in ("instagram", "youtube"):
    account = os.getenv(f"ZERNIO_{platform.upper()}_ID")
    if account:
        accounts.append({"platform": platform, "accountId": account})
payload = {"content": entry["caption"], "mediaItems": [{"type": "video", "url": args.video}],
           "platforms": accounts, "isDraft": True}
if not args.draft:
    print(json.dumps(payload, indent=2, ensure_ascii=False))
else:
    token = os.getenv("ZERNIO_API_KEY")
    if not token or not accounts:
        parser.error("Configura la clave de Zernio y al menos una cuenta de destino")
    body = json.dumps(payload, sort_keys=True).encode()
    request = Request("https://api.zernio.com/v2/posts", data=body, headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json",
        "Idempotency-Key": hashlib.sha256(body).hexdigest()})
    with urlopen(request, timeout=30) as response:
        print(response.read().decode())
