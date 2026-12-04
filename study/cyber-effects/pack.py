"""Produce un HTML autosufficiente, apribile offline da qualsiasi cartella."""
import argparse
import base64
from pathlib import Path

STUDY = Path(__file__).resolve().parent
RES = STUDY.parent.parent / "ike/resources"


def uri(file, mime):
    payload = base64.b64encode(file.read_bytes()).decode()
    return f"data:{mime};base64,{payload}"


def pack():
    html = (STUDY / "index.html").read_text()
    effects = (STUDY / "effects.js").read_text()
    gallery = (STUDY / "gallery.js").read_text()
    assets = [
        ("ike.svg", "image/svg+xml"), ("wordmark.svg", "image/svg+xml"),
        ("newtab-background.webp", "image/webp"), ("fonts/orbitron.ttf", "font/ttf")
    ]
    for filename, mime in assets:
        embedded = uri(RES / filename,mime)
        html = html.replace("../../ike/resources/" + filename, embedded)
        gallery = gallery.replace("${assets}" + filename, embedded)
    gallery = gallery.replace("qr-demo.png", uri(STUDY / "qr-demo.png", "image/png"))
    for name, body in (("effects",effects),("gallery",gallery)):
        script_tag = f'<script src="{name}.js" defer></script>'
        html = html.replace(script_tag, "")
        html = html.replace("</body>", f"<script>\n{body}\n</script></body>")
    return html


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(pack(), encoding="utf-8")
