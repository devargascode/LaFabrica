"""Exporta únicamente herramientas y HotLinks aprobados para la revisión en Git."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for private, public in [("factory.local.json", "tools.json"), ("offers.local.json", "offers.json")]:
    source = root / private
    if source.is_file():
        data = json.loads(source.read_text())
        output = root / "publication" / public
        output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        print(output.relative_to(root))
