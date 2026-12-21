"""Dessine toutes les pièces du profil en SVG animé (thèmes clair et sombre) dans assets/.

Le texte est converti en tracés : aucun service ni police externe, rendu identique partout.

Usage : uv run --with fonttools --with brotli python outils/profil.py ARCHIVO.woff2 B612MONO.woff2
"""

# ruff: noqa: E501
import html
import re
import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

W = 1200
X0, X1 = 36, 1164

THEMES = {
    "clair": {"ink": "#17191B", "ink2": "#6E7175", "trait": "#D2D2CC", "accent": "#DDF45B", "bord": "#A9BF2C"},
    "sombre": {"ink": "#ECECE8", "ink2": "#94989D", "trait": "#30353B", "accent": "#DDF45B", "bord": "none"},
}

PARCOURS = [
    (
        "2026 —",
        "Rétro-documentation d’un système d’information",
        "30 millions de lignes de code, 280 000 fichiers, 18 langages. Pipeline d’analyse de code exposé en MCP, développé avec des agents spécialisés.",
        "AGENTS / MCP",
    ),
    (
        "2026 —",
        "Usine agentique",
        "Spec-driven development : des agents rédigent et vérifient les spécifications qui alimentent le SDLC, avec revue humaine.",
        "SPEC-DRIVEN DEV / SDLC",
    ),
    (
        "2025 — 2026",
        "Computer vision industrielle",
        "Détection de corrosion sur images : extraction de ROI, détection, post-traitement, règles métier. Interface React pour expliquer le pipeline.",
        "COMPUTER VISION",
    ),
    (
        "2025",
        "Stage R&D, Confiance.ai",
        "Génération d’images par diffusion pour entraîner des classifieurs, protocole d’évaluation Trustworthy AI.",
        "DIFFUSION",
    ),
    (
        "2024",
        "DGAC",
        "ORIA, assistant local pour les tickets informatiques et RH : recherche sémantique et génération de réponses.",
        "NLP",
    ),
]

PROJETS = [
    ("jepa-demo", "Démonstrateur interactif de JEPA : masquage, espace latent, world model et agents en simulation.", "NEXT.JS / PYTHON", "2026"),
    ("immo_diffusion", "Génère la projection d’un bien immobilier à partir d’une photo et la compare à l’original.", "NEXT.JS / FASTAPI", "2026"),
    ("pulse-ai", "Application iOS de veille technique en IA.", "SWIFTUI / FASTAPI", "2026"),
    ("PATHFINDER.ai", "Recherche de stages à partir d’un CV, avec lettre de motivation générée.", "TYPESCRIPT", "2025"),
    ("Blob_IA", "Calcul d’itinéraires dans Paris : Dijkstra comparé à un algorithme inspiré du blob.", "JAVASCRIPT", "2025"),
    ("Graph_Scheduling", "Visualisation de graphes d’ordonnancement et détection de circuits.", "TYPESCRIPT", "2025"),
    ("DataCamp_", "Classification d’images de l’œil pour la détection de cancer.", "PYTHON", "2023"),
    ("rubiks-cube", "Simulateur et solveur de Rubik’s Cube.", "PYTHON", "2024"),
]

OUTILS = ["Computer Vision", "Digital Twin", "World Models", "Spec-Driven Development", "SDLC agentique", "PyTorch", "React"]

CSS = (
    ".f{fill:none;stroke-width:1;stroke-dasharray:1;animation:tirer 1.6s cubic-bezier(.65,.05,0,1) both}"
    ".r{animation:venir 1.2s cubic-bezier(.19,1,.22,1) both}"
    ".p{animation:paraitre 1.2s ease both}"
    "@keyframes tirer{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
    "@keyframes venir{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}"
    "@keyframes paraitre{from{opacity:0}to{opacity:1}}"
    "@media (prefers-reduced-motion:reduce){.f,.r,.p,.d{animation:none!important}}"
)


def draw(font, text, size, x, y, tracking=0.0):
    """Tracé SVG direct du texte, abscisse de fin et boîte englobante (pour les très grands mots)."""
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


class Face:
    def __init__(self, key, font):
        self.key, self.font = key, font
        self.glyphs, self.cmap = font.getGlyphSet(), font.getBestCmap()
        self.upm = font["head"].unitsPerEm

    def width(self, text, size, tracking=0.0):
        scale = size / self.upm
        return sum(
            (self.glyphs[self.cmap[ord(c)]].width * scale if ord(c) in self.cmap else size * 0.3)
            + tracking
            for c in text
        )

    def wrap(self, text, size, limit):
        lines, current = [], ""
        for word in text.split(" "):
            trial = f"{current} {word}".strip()
            if current and self.width(trial, size) > limit:
                lines.append(current)
                current = word
            else:
                current = trial
        return [*lines, current]


class Sheet:
    """Un document SVG : chaque glyphe est défini une fois, puis réutilisé."""

    def __init__(self, theme, height, label, width=W):
        self.c, self.height, self.width, self.label = THEMES[theme], height, width, label
        self.defs, self.extra_defs, self.body, self.css = {}, [], [], [CSS]

    def text(self, face, text, size, x, y, fill, tracking=0.0, anchor="start", attrs=""):
        if anchor == "end":
            x -= face.width(text, size, tracking) - tracking
        scale = size / face.upm
        uses = []
        for char in text:
            name = face.cmap.get(ord(char))
            if name is None:
                if char != " ":
                    print(f"glyphe absent : {char!r}", file=sys.stderr)
                x += size * 0.3 + tracking
                continue
            ref = f"{face.key}{face.font.getGlyphID(name)}"
            if ref not in self.defs:
                pen = SVGPathPen(face.glyphs, ntos=lambda v: str(round(v)))
                face.glyphs[name].draw(pen)
                self.defs[ref] = f'<path id="{ref}" d="{pen.getCommands()}"/>'
            if char != " ":
                uses.append(
                    f'<use href="#{ref}" transform="matrix({scale:.4f} 0 0 {-scale:.4f} {x:.1f} {y:.1f})"/>'
                )
            x += face.glyphs[name].width * scale + tracking
        self.body.append(f'<g fill="{fill}"{attrs}>{"".join(uses)}</g>')
        return x

    def rule(self, y, x0=X0, x1=X1, delay=0.0):
        self.body.append(
            f'<path class="f" pathLength="1" stroke="{self.c["trait"]}" style="animation-delay:{delay:.2f}s" d="M{x0} {y:.0f}H{x1}"/>'
        )

    def render(self):
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {self.height:.0f}" width="{self.width}" '
            f'height="{self.height:.0f}" role="img" aria-label="{html.escape(self.label)}"><style>{"".join(self.css)}</style>'
            f"<defs>{''.join(self.defs.values())}{''.join(self.extra_defs)}</defs>{''.join(self.body)}</svg>\n"
        )


def split_dot(path):
    """Sépare le point du i (contour le plus haut) du reste du tracé."""
    contours = [f"M{part}" for part in path.split("M") if part]
    top = min(contours, key=lambda c: float(re.match(r"M[-\d.]+[ ,]([-\d.]+)", c).group(1)))
    return "".join(c for c in contours if c is not top), top


def ouverture(theme, faces):
    c = THEMES[theme]
    title = faces["fin"].font
    _, _, (bx0, by0, bx1, by1) = draw(title, "sica", 100, 0, 0)
    size = 100 * (X1 - X0) / (bx1 - bx0)
    top = 112
    word_h = (by1 - by0) * size / 100
    baseline = top - by0 * size / 100
    x = X0 - bx0 * size / 100
    s_path, x, _ = draw(title, "s", size, x, baseline)
    i_path, x, _ = draw(title, "i", size, x, baseline)
    ca_path, _, _ = draw(title, "ca", size, x, baseline)
    stem, dot = split_dot(i_path)
    bottom = top + word_h

    sheet = Sheet(
        theme,
        bottom + 214,
        "sica — consultant Data et IA : computer vision, digital twin, world models, usine agentique",
    )
    sheet.text(faces["mono"], "SICA", 14, X0, 42, c["ink"], 2.2, attrs=' class="p"')
    sheet.text(
        faces["mono"], "CONSULTANT DATA & IA", 14, X1, 42, c["ink2"], 2.2, "end", ' class="p"'
    )
    sheet.rule(62)

    gy, gh = top - 40, word_h + 80
    matrix = "0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0"
    seeds = ";".join(str(n) for n in (3, 17, 5, 23, 8, 29, 2, 19, 13, 31, 7, 27, 4, 21, 9, 25, 6, 11))
    noise = (
        '<feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="2" seed="11">'
        f'<animate attributeName="seed" begin="venir.begin" dur="3.6s" values="{seeds}" calcMode="discrete" fill="freeze"/>'
        f'</feTurbulence><feColorMatrix type="matrix" values="{matrix}"/>'
    )
    box = f'filterUnits="userSpaceOnUse" x="0" y="{gy:.0f}" width="{W}" height="{gh:.0f}" color-interpolation-filters="sRGB"'
    sheet.extra_defs.append(
        # Le mot sort du bruit : flou qui se resserre, grain qui change à chaque pas, seuil qui descend.
        f'<filter id="mot" {box}><feGaussianBlur in="SourceGraphic" stdDeviation="0" result="b">'
        '<animate attributeName="stdDeviation" begin="venir.begin" dur="3.6s" values="30;16;5;0" keyTimes="0;.35;.75;1" fill="freeze"/>'
        f'</feGaussianBlur>{noise}<feComponentTransfer result="m"><feFuncA type="linear" slope="16" intercept="-10.6">'
        '<animate id="venir" attributeName="intercept" begin="0s;partir.end+1.2s" dur="3.6s" values="-10.6;-8.6;-5.5;1" keyTimes="0;.3;.75;1" fill="freeze"/>'
        '<animate id="partir" attributeName="intercept" begin="venir.end+18s" dur="1.4s" values="1;-10.6" fill="freeze"/>'
        '</feFuncA></feComponentTransfer><feComposite in="b" in2="m" operator="in"/></filter>'
        f'<filter id="grain" {box}>{noise}<feComponentTransfer result="m"><feFuncA type="linear" slope="16" intercept="-9.9"/>'
        '</feComponentTransfer><feComposite in="SourceGraphic" in2="m" operator="in"/></filter>'
        '<radialGradient id="fondu"><stop offset=".55" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        f'<mask id="bords"><rect x="0" y="{gy:.0f}" width="{W}" height="{gh:.0f}" fill="url(#fondu)"/></mask>'
    )
    sheet.body.append(
        f'<g mask="url(#bords)"><rect x="0" y="{gy:.0f}" width="{W}" height="{gh:.0f}" fill="{c["ink"]}" filter="url(#grain)" opacity="0">'
        '<animate attributeName="opacity" begin="venir.begin" dur="3.6s" values="0;.8;.6;0" keyTimes="0;.2;.7;1" fill="freeze"/></rect></g>'
        f'<path fill="{c["ink"]}" filter="url(#mot)" d="{s_path}{stem}{ca_path}"/>'
        # Le point du i tombe en dernier, dans la couleur de l'avatar.
        f'<path fill="{c["accent"]}" stroke="{c["bord"]}" stroke-width="1" opacity="0" d="{dot}">'
        '<animate attributeName="opacity" begin="venir.end-0.2s" dur=".25s" values="0;1" fill="freeze"/>'
        '<animate attributeName="opacity" begin="partir.begin" dur=".4s" values="1;0" fill="freeze"/>'
        '<animateTransform attributeName="transform" type="translate" begin="venir.end-0.2s" dur="1s" values="0 -46;0 0" '
        'calcMode="spline" keyTimes="0;1" keySplines=".19 1 .22 1" fill="freeze"/></path>'
    )

    lines = (
        "Computer vision, digital twin, world models.",
        "Usine agentique : spec-driven development, SDLC.",
    )
    for i, line in enumerate(lines):
        y = bottom + 92 + i * 48
        sheet.extra_defs.append(
            f'<clipPath id="c{i}"><rect x="0" y="{y - 38:.0f}" width="{W}" height="52"/></clipPath>'
        )
        sheet.body.append(f'<g clip-path="url(#c{i})">')
        sheet.text(
            faces["texte"],
            line,
            35,
            X0,
            y,
            c["ink"],
            0.2,
            attrs=f' class="l" style="animation-delay:{2.2 + i * 0.14:.2f}s"',
        )
        sheet.body.append("</g>")
    sheet.css.append(
        ".l{transform-box:fill-box;animation:monter 1.3s cubic-bezier(.19,1,.22,1) both}"
        "@keyframes monter{from{transform:translateY(120%)}to{transform:none}}"
        "@media (prefers-reduced-motion:reduce){.l{animation:none}}"
    )
    return sheet.render()


def parcours(theme, faces):
    c = THEMES[theme]
    rows, y = [], 96
    for period, title, desc, tag in PARCOURS:
        lines = faces["texte"].wrap(desc, 21, 720)
        rows.append((y, period, title, lines, tag))
        y += 92 + len(lines) * 31 + 44
    sheet = Sheet(
        theme, y + 10, "Parcours : " + " ; ".join(f"{p} {t}. {d}" for p, t, d, _ in PARCOURS)
    )
    sheet.text(faces["mono"], "PARCOURS", 14, X0, 42, c["ink"], 2.2, attrs=' class="p"')
    sheet.text(faces["mono"], "2024 — 2026", 14, X1, 42, c["ink2"], 2.2, "end", ' class="p"')
    for i, (top, period, title, lines, tag) in enumerate(rows):
        delay = 0.15 + i * 0.12
        sheet.rule(top - 34, delay=delay)
        sheet.body.append(f'<g class="r" style="animation-delay:{delay + 0.2:.2f}s">')
        if period.endswith("—"):
            sheet.body.append(
                f'<circle class="d" cx="{X0 + 5}" cy="{top + 21}" r="5" fill="{c["accent"]}" stroke="{c["bord"]}" stroke-width="1"/>'
            )
            sheet.text(faces["mono"], period, 14, X0 + 22, top + 26, c["ink"], 1.6)
        else:
            sheet.text(faces["mono"], period, 14, X0, top + 26, c["ink2"], 1.6)
        sheet.text(faces["titre"], title, 33, 300, top + 30, c["ink"], 0.2)
        for n, line in enumerate(lines):
            sheet.text(faces["texte"], line, 21, 300, top + 76 + n * 31, c["ink2"], 0.15)
        sheet.text(faces["mono"], tag, 12, X0, top + 56, c["ink2"], 1.4)
        sheet.body.append("</g>")
    sheet.rule(y - 34, delay=0.15 + len(rows) * 0.12)
    sheet.css.append(
        ".d{animation:battre 2.4s ease-in-out infinite}@keyframes battre{50%{opacity:.25}}"
    )
    return sheet.render()


def entete(theme, faces, left, right):
    c = THEMES[theme]
    sheet = Sheet(theme, 84, left.capitalize())
    sheet.text(faces["mono"], left, 14, X0, 52, c["ink"], 2.2, attrs=' class="p"')
    sheet.text(faces["mono"], right, 14, X1, 52, c["ink2"], 2.2, "end", ' class="p"')
    return sheet.render()


def carte(theme, faces, projet, column, order):
    c = THEMES[theme]
    name, desc, tech, year = projet
    x0, x1 = (36, 588) if column == 0 else (12, 564)
    lines = faces["texte"].wrap(desc, 21, x1 - x0 - 70)
    sheet = Sheet(theme, 268, f"{name} — {desc}", width=600)
    delay = 0.1 + order * 0.08
    sheet.rule(14, x0, x1, delay)
    sheet.body.append(f'<g class="r" style="animation-delay:{delay + 0.2:.2f}s">')
    sheet.text(faces["mono"], tech, 13, x0, 48, c["ink2"], 1.6)
    sheet.text(faces["mono"], year, 13, x1, 48, c["ink2"], 1.6, "end")
    size = 46
    while faces["fin"].width(name, size) > x1 - x0 - 60:
        size -= 1
    sheet.text(faces["fin"], name, size, x0 - 2, 136, c["ink"], 0.4)
    for n, line in enumerate(lines):
        sheet.text(faces["texte"], line, 21, x0, 186 + n * 31, c["ink2"], 0.15)
    ax, ay = x1 - 32, 112
    sheet.body.append(
        f'<circle cx="{ax + 12}" cy="{ay + 12}" r="19" fill="{c["accent"]}" stroke="{c["bord"]}" stroke-width="1"/>'
        f'<path fill="none" stroke="#17191B" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" '
        f'd="M{ax + 5} {ay + 19}L{ax + 19} {ay + 5}M{ax + 8} {ay + 5}H{ax + 19}V{ay + 16}"/></g>'
    )
    return sheet.render()


def pied(theme, faces):
    c = THEMES[theme]
    sheet = Sheet(theme, 250, "Domaines et outils : " + ", ".join(OUTILS))
    sheet.rule(14)
    line = " — ".join(OUTILS) + " — "
    span = faces["fin"].width(line, 96, 1)
    sheet.extra_defs.append(f'<clipPath id="fenetre"><rect x="{X0}" y="30" width="{X1 - X0}" height="140"/></clipPath>')
    sheet.body.append('<g clip-path="url(#fenetre)"><g class="m">')
    sheet.text(faces["fin"], line + line, 96, X0, 136, c["ink"], 1)
    sheet.body.append("</g></g>")
    sheet.css.append(
        f".m{{animation:defiler 46s linear infinite}}@keyframes defiler{{to{{transform:translateX(-{span:.0f}px)}}}}"
        "@media (prefers-reduced-motion:reduce){.m{animation:none}}"
    )
    sheet.rule(188)
    sheet.text(faces["mono"], "SICA", 14, X0, 222, c["ink"], 2.2)
    sheet.text(faces["mono"], "2026", 14, X1, 222, c["ink2"], 2.2, "end")
    return sheet.render()


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def picture(name, alt, width="100%"):
    return (
        f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{name}-sombre.svg">'
        f'<img src="assets/{name}-clair.svg" width="{width}" alt="{html.escape(alt)}"></picture>'
    )


def write_readme(path):
    parts = [
        picture("ouverture", "sica — consultant Data et IA : computer vision, digital twin, world models, usine agentique"),
        picture("parcours", "Parcours : " + " ; ".join(f"{p} {t}. {d}" for p, t, d, _ in PARCOURS)),
        picture("projets", "Projets"),
    ]
    for i in range(0, len(PROJETS), 2):
        parts.append(
            "".join(
                f'<a href="https://github.com/Simon-Cln/{name}">{picture("carte-" + slug(name), f"{name} — {desc}", "49.9%")}</a>'
                for name, desc, _, _ in PROJETS[i : i + 2]
            )
        )
    parts.append(picture("pied", "Domaines et outils : " + ", ".join(OUTILS)))
    path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")


def main():
    archivo, b612 = sys.argv[1], sys.argv[2]

    def instance(wght, wdth):
        return instancer.instantiateVariableFont(TTFont(archivo), {"wght": wght, "wdth": wdth})

    faces = {
        "fin": Face("a", instance(200, 125)),
        "titre": Face("b", instance(300, 112)),
        "texte": Face("c", instance(340, 104)),
        "mono": Face("m", TTFont(b612)),
    }
    out = Path(__file__).resolve().parent.parent / "assets"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.svg"):
        old.unlink()
    for theme in THEMES:
        files = {
            "ouverture": ouverture(theme, faces),
            "parcours": parcours(theme, faces),
            "projets": entete(theme, faces, "PROJETS", f"{len(PROJETS)} DÉPÔTS"),
            "pied": pied(theme, faces),
        }
        for i, projet in enumerate(PROJETS):
            files[f"carte-{slug(projet[0])}"] = carte(theme, faces, projet, i % 2, i)
        for name, content in files.items():
            (out / f"{name}-{theme}.svg").write_text(content, encoding="utf-8")
    write_readme(out.parent / "README.md")
    total = sum(f.stat().st_size for f in out.glob("*.svg"))
    print(f"{len(list(out.glob('*.svg')))} fichiers, {total // 1024} Ko")


if __name__ == "__main__":
    main()
