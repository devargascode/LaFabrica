"""Renderiza la herramienta con su resultado real como demostración vertical."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
from shutil import which

def render(url, destination):
    destination.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=destination.parent) as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("chromium"), args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 360, "height": 640}, device_scale_factor=2)
        page.goto(url, wait_until="networkidle")
        for i, selector in enumerate(["h1", "form", "aside"]):
            page.locator(selector).first.evaluate("(el) => el.scrollIntoView({block:'start'})")
            page.screenshot(path=str(Path(tmp) / f"{i}.png"))
        browser.close()
        movie = Path(tmp) / "demo.mp4"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-framerate", "1/3", "-i",
                        str(Path(tmp) / "%d.png"), "-r", "24", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(movie)], check=True)
        movie.replace(destination)
