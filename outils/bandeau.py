"""Dessine l'ouverture du profil (claire et sombre) en SVG animé, texte converti en tracés.

Le mot « sica » se forme à partir d'un grain, comme une image qui sort du bruit.

Usage : uv run --with fonttools --with brotli python outils/bandeau.py ARCHIVO.woff2 B612MONO.woff2
"""

# ruff: noqa: E501
import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

W = 1200
X0, X1 = 36, 1164
WORD = "sica"
LINES = (
    "Vision par ordinateur et données synthétiques.",
    "RAG, agents, et les interfaces pour s’en servir.",
)
LEFT = "SICA"
RIGHT = "CONSULTANT DATA & IA"
FOOT_LEFT = "MASTER DATA & IA, EFREI PARIS"
FOOT_RIGHT = "2026"

THEMES = {
    "clair": {"ink": "#17191B", "ink2": "#7B7E82", "trait": "#D2D2CC"},
    "sombre": {"ink": "#ECECE8", "ink2": "#8B8F94", "trait": "#30353B"},
}


def draw(font, text, size, x, y, tracking=0.0):
    """Tracé SVG du texte, abscisse de fin, et boîte englobante."""
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    scale = size / font["head"].unitsPerEm
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    box = BoundsPen(glyphs)
    for char in text:
        name = cmap.get(ord(char))
        if name is None:
            x += size * 0.3 + tracking
            continue
        matrix = (scale, 0, 0, -scale, x, y)
        glyphs[name].draw(TransformPen(pen, matrix))
        glyphs[name].draw(TransformPen(box, matrix))
        x += glyphs[name].width * scale + tracking
    return pen.getCommands(), x, box.bounds


def build(theme, title, text, mono):
    c = THEMES[theme]

    # Le mot occupe toute la largeur : on mesure à 100 px puis on met à l'échelle.
    _, _, (bx0, by0, bx1, by1) = draw(title, WORD, 100, 0, 0)
    size = 100 * (X1 - X0) / (bx1 - bx0)
    word_top = 104
    word_h = (by1 - by0) * size / 100
    baseline = word_top - by0 * size / 100
    word, _, _ = draw(title, WORD, size, X0 - bx0 * size / 100, baseline)
    word_bottom = word_top + word_h

    line_y = [word_bottom + 84, word_bottom + 128]
    foot_rule = line_y[1] + 46
    height = int(foot_rule + 44)

    left, _, _ = draw(mono, LEFT, 11, X0, 40, 1.8)
    _, rw, _ = draw(mono, RIGHT, 11, 0, 0, 1.8)
    right, _, _ = draw(mono, RIGHT, 11, X1 - rw, 40, 1.8)
    foot_l, _, _ = draw(mono, FOOT_LEFT, 11, X0, foot_rule + 26, 1.8)
    _, fw, _ = draw(mono, FOOT_RIGHT, 11, 0, 0, 1.8)
    foot_r, _, _ = draw(mono, FOOT_RIGHT, 11, X1 - fw, foot_rule + 26, 1.8)

    css = (
        f".e{{fill:{c['ink']}}}.g{{fill:{c['ink2']}}}"
        f".f{{fill:none;stroke:{c['trait']};stroke-width:1;stroke-dasharray:1;"
        "animation:tirer 1.6s cubic-bezier(.65,.05,0,1) both}"
        ".l{transform-box:fill-box;animation:monter 1.3s cubic-bezier(.19,1,.22,1) both}"
        ".p{animation:paraitre 1.2s ease both}"
        "@keyframes tirer{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
        "@keyframes monter{from{transform:translateY(115%)}to{transform:none}}"
        "@keyframes paraitre{from{opacity:0}to{opacity:1}}"
        "@media (prefers-reduced-motion:reduce){.f,.l,.p{animation:none}}"
    )

    gy, gh = word_top - 40, word_h + 80
    matrix = "0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0"
    defs = (
        # Le mot : ne passe que là où le grain dépasse un seuil, et le seuil descend.
        f'<filter id="mot" filterUnits="userSpaceOnUse" x="0" y="{gy:.0f}" width="{W}" height="{gh:.0f}" color-interpolation-filters="sRGB">'
        '<feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed="11"/>'
        f'<feColorMatrix type="matrix" values="{matrix}"/>'
        '<feComponentTransfer result="m"><feFuncA type="linear" slope="16" intercept="-10.6">'
        '<animate id="venir" attributeName="intercept" begin="0s;partir.end+1.2s" dur="3.2s" values="-10.6;-9.4;-6.5;1" keyTimes="0;.25;.7;1" fill="freeze"/>'
        '<animate id="partir" attributeName="intercept" begin="venir.end+16s" dur="1.4s" values="1;-10.6" fill="freeze"/>'
        "</feFuncA></feComponentTransfer>"
        '<feComposite in="SourceGraphic" in2="m" operator="in"/></filter>'
        # Le grain autour du mot, qui s'efface quand le mot est formé.
        f'<filter id="grain" filterUnits="userSpaceOnUse" x="0" y="{gy:.0f}" width="{W}" height="{gh:.0f}" color-interpolation-filters="sRGB">'
        '<feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed="11"/>'
        f'<feColorMatrix type="matrix" values="{matrix}"/>'
        '<feComponentTransfer result="m"><feFuncA type="linear" slope="16" intercept="-9.9"/></feComponentTransfer>'
        '<feComposite in="SourceGraphic" in2="m" operator="in"/></filter>'
        '<radialGradient id="fondu"><stop offset=".55" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="bords"><rect x="0" y="{gy:.0f}" width="{W}" height="{gh:.0f}" fill="url(#fondu)"/></mask>'
    )

    body = [
        f'<path class="e p" d="{left}"/><path class="g p" d="{right}"/>',
        f'<path class="f" pathLength="1" d="M{X0} 58H{X1}"/>',
        f'<g mask="url(#bords)"><rect x="0" y="{gy:.0f}" width="{W}" height="{gh:.0f}" fill="{c["ink"]}" filter="url(#grain)" opacity="0">'
        '<animate attributeName="opacity" begin="venir.begin" dur="3.2s" values="0;.8;.6;0" keyTimes="0;.2;.7;1" fill="freeze"/></rect></g>',
        f'<path fill="{c["ink"]}" filter="url(#mot)" d="{word}"/>',
    ]
    for i, (sentence, y) in enumerate(zip(LINES, line_y, strict=True)):
        path, _, _ = draw(text, sentence, 31, X0, y, 0.2)
        body.append(
            f'<clipPath id="c{i}"><rect x="0" y="{y - 34:.0f}" width="{W}" height="46"/></clipPath>'
            f'<g clip-path="url(#c{i})"><path class="e l" style="animation-delay:{2.2 + i * 0.14:.2f}s" d="{path}"/></g>'
        )
    body.append(
        f'<path class="f" pathLength="1" style="animation-delay:.4s" d="M{X0} {foot_rule:.0f}H{X1}"/>'
    )
    body.append(
        f'<path class="g p" style="animation-delay:2.8s" d="{foot_l}"/>'
        f'<path class="g p" style="animation-delay:2.8s" d="{foot_r}"/>'
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}" role="img" '
        'aria-label="sica — consultant Data et IA : vision par ordinateur, données synthétiques, RAG, agents">'
        f"<style>{css}</style><defs>{defs}</defs>{''.join(body)}</svg>\n"
    )


def main():
    archivo, b612 = sys.argv[1], sys.argv[2]
    title = instancer.instantiateVariableFont(TTFont(archivo), {"wght": 200, "wdth": 125})
    text = instancer.instantiateVariableFont(TTFont(archivo), {"wght": 300, "wdth": 108})
    mono = TTFont(b612)
    out = Path(__file__).resolve().parent.parent / "assets"
    out.mkdir(exist_ok=True)
    for theme in THEMES:
        (out / f"bandeau-{theme}.svg").write_text(build(theme, title, text, mono), encoding="utf-8")
        print(out / f"bandeau-{theme}.svg")


if __name__ == "__main__":
    main()
