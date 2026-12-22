"""Dessine des propositions d'avatar (PNG 800 px) dans avatars/, hors dépôt.

Même style que le profil : Instrument Sans medium, ciel peint dans les tons de l'accent.
GitHub recadre l'avatar en cercle : tout tient dans le disque central.

Le rendu passe par Chrome sans interface : resvg ne dessine pas le ciel peint (filtres de
déplacement), et c'est le moteur qui affiche le profil sur GitHub.

Usage : uv run --with fonttools --with brotli python outils/avatars.py INSTRUMENTSANS.woff2
"""

# ruff: noqa: E501
import re
import subprocess
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from profil import SERRE, THEMES, draw, split_dot

S = 800
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def ciel(theme):
    """Le fond peint du profil, au format carré."""
    base, taches = THEMES[theme]["ciel"]
    formes = [(170, 150, 300, 170), (640, 650, 330, 210), (430, 470, 260, 220), (690, 120, 240, 130), (90, 690, 280, 180), (380, 40, 260, 90)]
    ellipses = "".join(
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" opacity=".92"/>'
        for (cx, cy, rx, ry), fill in zip(formes, taches)
    )
    defs = (
        f'<filter id="d" filterUnits="userSpaceOnUse" x="-80" y="-80" width="{S + 160}" height="{S + 160}">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.006 0.014" numOctaves="4" seed="11" result="a"/>'
        '<feDisplacementMap in="SourceGraphic" in2="a" scale="240" xChannelSelector="R" yChannelSelector="G" result="b"/>'
        '<feTurbulence type="fractalNoise" baseFrequency="0.035 0.11" numOctaves="3" seed="4" result="c"/>'
        '<feDisplacementMap in="b" in2="c" scale="44" xChannelSelector="G" yChannelSelector="B"/></filter>'
        f'<filter id="f" filterUnits="userSpaceOnUse" x="-300" y="-300" width="{S + 600}" height="{S + 600}"><feGaussianBlur stdDeviation="40"/></filter>'
    )
    body = f'<rect width="{S}" height="{S}" fill="{base}"/><g filter="url(#d)"><g filter="url(#f)">{ellipses}</g></g>'
    return defs, body


def boite(path):
    xs, ys = [], []
    for command, values in re.findall(r"([MLHVQC])([^MLHVQCZ]*)", path):
        numbers = [float(v) for v in re.findall(r"-?[\d.]+", values)]
        if command == "H":
            xs += numbers
        elif command == "V":
            ys += numbers
        else:
            xs += numbers[0::2]
            ys += numbers[1::2]
    return min(xs), min(ys), max(xs), max(ys)


def mot(font, largeur, encre, point, cy=420):
    """« sica » centré, le point du i remplacé par un disque."""
    _, _, (x0, y0, x1, y1) = draw(font, "sica", 100, 0, 0, SERRE * 100)
    size = 100 * largeur / (x1 - x0)
    x = S / 2 - (x0 + x1) / 2 * size / 100
    y = cy + (y1 - y0) * size / 200 - y1 * size / 100
    s, x, _ = draw(font, "s", size, x, y, SERRE * size)
    i, x, _ = draw(font, "i", size, x, y, SERRE * size)
    ca, _, _ = draw(font, "ca", size, x, y, SERRE * size)
    stem, dot = split_dot(i)
    bx0, by0, bx1, by1 = boite(dot)
    r = (bx1 - bx0) * 0.62
    return (
        f'<path fill="{encre}" d="{s}{stem}{ca}"/>'
        f'<circle cx="{(bx0 + bx1) / 2:.1f}" cy="{(by0 + by1) / 2 - r * 0.2:.1f}" r="{r:.1f}" fill="{point}"/>'
    )


def lettre(font, hauteur, encre):
    _, _, (x0, y0, x1, y1) = draw(font, "s", 100, 0, 0)
    size = 100 * hauteur / (y1 - y0)
    x = S / 2 - (x0 + x1) / 2 * size / 100
    y = S / 2 - (y0 + y1) / 2 * size / 100
    return f'<path fill="{encre}" d="{draw(font, "s", size, x, y)[0]}"/>'


def svg(defs, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}" width="{S}" height="{S}"><defs>{defs}</defs>{body}</svg>'


def main():
    font = instancer.instantiateVariableFont(TTFont(sys.argv[1]), {"wght": 500, "wdth": 100})
    clair, sombre = THEMES["clair"], THEMES["sombre"]
    jaune, encre = clair["accent"], clair["ink"]
    dc, bc = ciel("clair")
    ds, bs = ciel("sombre")
    variants = {
        "1-ciel-mot": svg(dc, bc + mot(font, 470, encre, "#FFFFFF")),
        "2-ciel-s": svg(dc, bc + lettre(font, 400, encre)),
        "3-ciel-disque": svg(dc, bc + f'<circle cx="{S / 2}" cy="{S / 2}" r="150" fill="#FFFFFF"/>'),
        "4-nuit-mot": svg(ds, bs + mot(font, 470, sombre["ink"], jaune)),
        "5-nuit-disque": svg(ds, bs + f'<circle cx="{S / 2}" cy="{S / 2}" r="150" fill="{jaune}"/>'),
        "6-uni-mot": svg("", f'<rect width="{S}" height="{S}" fill="{jaune}"/>' + mot(font, 470, encre, "#FFFFFF")),
    }
    out = Path(__file__).resolve().parent.parent / "avatars"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    for name, content in variants.items():
        source = out / f"{name}.svg"
        source.write_text(content, encoding="utf-8")
        subprocess.run(
            [CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", f"--window-size={S},{S}",
             f"--screenshot={out / f'{name}.png'}", source.as_uri()],
            check=True, capture_output=True,
        )
        source.unlink()
        print(out / f"{name}.png")


if __name__ == "__main__":
    main()
