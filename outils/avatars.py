"""Dessine des propositions d'avatar (PNG 800 px) dans avatars/, hors dépôt.

Usage : uv run --with fonttools --with brotli --with resvg-py python outils/avatars.py ARCHIVO.woff2
"""

# ruff: noqa: E501
import sys
from pathlib import Path

import resvg_py
from profil import draw
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

INK, LIGHT, PAPER = "#17191B", "#ECECE8", "#F3F3F0"


def centered(font, text, target, axis="h", cx=400, cy=400):
    _, _, (x0, y0, x1, y1) = draw(font, text, 100, 0, 0)
    size = 100 * target / ((y1 - y0) if axis == "h" else (x1 - x0))
    x = cx - (x0 + x1) / 2 * size / 100
    y = cy - (y0 + y1) / 2 * size / 100
    return draw(font, text, size, x, y)[0]


def grain(name, intercept, freq=0.32):
    matrix = "0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0"
    return (
        f'<filter id="{name}" filterUnits="userSpaceOnUse" x="0" y="0" width="800" height="800" color-interpolation-filters="sRGB">'
        f'<feTurbulence type="fractalNoise" baseFrequency="{freq}" numOctaves="2" seed="11"/>'
        f'<feColorMatrix type="matrix" values="{matrix}"/>'
        f'<feComponentTransfer result="m"><feFuncA type="linear" slope="16" intercept="{intercept}"/></feComponentTransfer>'
        '<feComposite in="SourceGraphic" in2="m" operator="in"/></filter>'
    )


def svg(bg, body, defs=""):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 800" width="800" height="800">'
        f'<defs>{defs}</defs><rect width="800" height="800" fill="{bg}"/>{body}</svg>'
    )


def main():
    thin = instancer.instantiateVariableFont(TTFont(sys.argv[1]), {"wght": 200, "wdth": 125})
    bold = instancer.instantiateVariableFont(TTFont(sys.argv[1]), {"wght": 500, "wdth": 125})
    s = centered(thin, "s", 300)
    s_bold = centered(bold, "s", 330)
    variants = {
        "1-s-encre": svg(INK, f'<path fill="{LIGHT}" d="{s}"/>'),
        "2-s-papier": svg(PAPER, f'<path fill="{INK}" d="{s}"/>'),
        "3-s-grain": svg(
            INK,
            f'<rect width="800" height="800" fill="{LIGHT}" filter="url(#fond)" opacity=".55"/>'
            f'<path fill="{LIGHT}" filter="url(#lettre)" d="{s_bold}"/>',
            grain("fond", -9.6) + grain("lettre", -6.6),
        ),
        "4-s-macro": svg(INK, f'<path fill="{LIGHT}" d="{centered(thin, "s", 980, cx=430, cy=380)}"/>'),
        "5-mot": svg(INK, f'<path fill="{LIGHT}" d="{centered(thin, "sica", 520, axis="w")}"/>'),
        "6-disque-grain": svg(
            INK,
            f'<rect width="800" height="800" fill="{LIGHT}" filter="url(#fond)" opacity=".5"/>'
            f'<circle cx="400" cy="400" r="210" fill="{LIGHT}" filter="url(#disque)"/>',
            grain("fond", -9.7) + grain("disque", -7.2),
        ),
    }
    word = centered(thin, "sica", 520, axis="w")
    colours = {
        "nuit": ("#14213D", "#F3F3F0"),
        "sapin": ("#17352B", "#EDEBDD"),
        "bordeaux": ("#4A1722", "#F4E9E4"),
        "bleu-vif": ("#2443F5", "#FFFFFF"),
        "orange": ("#FF5A00", "#17191B"),
        "sable": ("#E6DCC8", "#17191B"),
        "lilas": ("#CDC6F5", "#1B1740"),
        "citron": ("#DDF45B", "#17191B"),
    }
    for name, (bg, fg) in colours.items():
        variants[f"mot-{name}"] = svg(bg, f'<path fill="{fg}" d="{word}"/>')
    out = Path(__file__).resolve().parent.parent / "avatars"
    out.mkdir(exist_ok=True)
    for name, content in variants.items():
        (out / f"{name}.png").write_bytes(bytes(resvg_py.svg_to_bytes(svg_string=content)))
        print(out / f"{name}.png")


if __name__ == "__main__":
    main()
