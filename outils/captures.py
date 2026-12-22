"""Prépare les captures des projets : recadrage, deux teintes (encre et papier), marges transparentes.

Les sources sont les images de démonstration des dépôts eux-mêmes, téléchargées dans un dossier.

Usage : uv run --with pillow python outils/captures.py DOSSIER_SOURCES
"""

import hashlib
import io
import sys
from pathlib import Path

from PIL import Image, ImageOps

# Zone de l'image dans la vignette (unités d'un cadre 500 × 260), puis taille réelle ×2.
BOX = (0, 34, 464, 246)
CANVAS = (1000, 520)
TONES = {
    "clair": ("#17191B", "#F3F3F0", "#D2D2CC"),
    "sombre": ("#14171A", "#D9D9D4", "#30353B"),
}
# projet : (fichier, image du GIF, recadrage dans la source)
SOURCES = {
    "computervisionlesson": ("chouette.jpg", 0, (180, 0, 1340, 530)),
    "scan-defect-detection": ("ahctt.gif", 15, (0, 0, 960, 438)),
    "jepa-demo": ("jepa.jpg", 0, (40, 130, 1460, 778)),
    "pulse-ai": ("pulse.jpg", 0, (200, 60, 1310, 567)),
    "blob-routing": ("blob.gif", 360, (380, 60, 1880, 745)),
    "retina-screen": ("retina.jpg", 0, (0, 0, 1456, 665)),
    "graph-scheduling": ("graph.gif", 93, (240, 300, 1600, 921)),
    "pathfinder": ("pathfinder.jpg", 0, (0, 58, 1456, 723)),
    "rubiks-cube": ("rubiks.gif", 50, (30, 40, 600, 300)),
}


def frame(path, index, crop):
    image = Image.open(path)
    image.seek(index)
    return image.convert("RGB").crop(crop)


def immo(src):
    before = Image.open(src / "immo_a.png").convert("RGB").crop((0, 200, 1536, 901))
    after = Image.open(src / "immo_b.png").convert("RGB").crop((0, 200, 1536, 901))
    before.paste(after.crop((768, 0, 1536, 701)), (768, 0))
    before.paste((255, 255, 255), (766, 0, 770, 701))
    return before


def main():
    src = Path(sys.argv[1])
    out = Path(__file__).resolve().parent.parent / "assets"
    for old in out.glob("capture-*.webp"):
        old.unlink()
    pictures = {name: frame(src / f, i, crop) for name, (f, i, crop) in SOURCES.items()}
    pictures["immo-diffusion"] = immo(src)
    # Rubik : on ne garde que la fenêtre du simulateur, posée sur un fond clair au bon format.
    window = frame(src / "rubiks.gif", 50, (42, 44, 418, 296))
    pictures["rubiks-cube"] = Image.new("RGB", (556, 254), (250, 250, 250))
    pictures["rubiks-cube"].paste(window, (90, 1))
    x0, y0, x1, y1 = (v * 2 for v in BOX)
    for name, picture in pictures.items():
        grey = ImageOps.autocontrast(ImageOps.grayscale(picture), cutoff=1)
        grey = ImageOps.fit(grey, (x1 - x0, y1 - y0), Image.LANCZOS)
        for theme, (dark, light, edge) in TONES.items():
            toned = ImageOps.colorize(grey, dark, light)
            toned = ImageOps.expand(ImageOps.crop(toned, 2), 2, edge)
            canvas = Image.new("RGBA", CANVAS, (0, 0, 0, 0))
            canvas.paste(toned, (x0, y0))
            # Le filet du haut de la ligne se prolonge au-dessus de la capture.
            canvas.paste(Image.new("RGBA", (x1 - x0, 2), edge), (x0, 27))
            data = io.BytesIO()
            canvas.save(data, "WEBP", quality=82, method=6)
            mark = hashlib.sha256(data.getvalue()).hexdigest()[:6]
            (out / f"capture-{name}-{theme}-{mark}.webp").write_bytes(data.getvalue())
            print(name, theme, len(data.getvalue()) // 1024, "Ko")


if __name__ == "__main__":
    main()
