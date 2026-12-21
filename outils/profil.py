"""Dessine toutes les pièces du profil en SVG animé (français et anglais, clair et sombre).

Le texte est converti en tracés : aucun service ni police externe, rendu identique partout.
Les fichiers portent une empreinte de leur contenu, pour qu'un navigateur ne garde pas une
ancienne version en cache. Le script écrit aussi README.md et README.en.md.

Usage : uv run --with fonttools --with brotli python outils/profil.py ARCHIVO.woff2 B612MONO.woff2
"""

# ruff: noqa: E501
import hashlib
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
REPO = "https://github.com/Simon-Cln"

THEMES = {
    "clair": {
        "ink": "#17191B",
        "ink2": "#6E7175",
        "trait": "#D2D2CC",
        "accent": "#DDF45B",
        "bord": "#A9BF2C",
    },
    "sombre": {
        "ink": "#ECECE8",
        "ink2": "#94989D",
        "trait": "#30353B",
        "accent": "#DDF45B",
        "bord": "none",
    },
}

TEXTES = {
    "fr": {
        "role": "CONSULTANT DATA & IA",
        "lignes": (
            "Computer vision, digital twin, world models.",
            "Usine agentique : spec-driven development, SDLC.",
        ),
        "alt": "sica — consultant Data et IA : computer vision, digital twin, world models, usine agentique",
        "autre": ("ENGLISH VERSION", "README.en.md"),
        "parcours": "PARCOURS",
        "usine": ("USINE AGENTIQUE", "SPEC-DRIVEN DEVELOPMENT"),
        "renvoi": "RENVOI",
        "etapes": [
            ("BESOIN", "sources, décisions"),
            ("SPÉCIFICATION", "cas d’usage, contrats"),
            ("AGENTS", "rédigent, vérifient"),
            ("REVUE HUMAINE", "accepte ou renvoie"),
            ("CODE", "back, BFF, front"),
        ],
        "projets": ("PROJETS", "DÉPÔTS"),
        "outils": [
            "Computer Vision",
            "Digital Twin",
            "World Models",
            "Spec-Driven Development",
            "SDLC agentique",
            "PyTorch",
            "React",
        ],
        "texte": ("Version texte", "Parcours", "Usine agentique", "Projets"),
    },
    "en": {
        "role": "DATA & AI CONSULTANT",
        "lignes": (
            "Computer vision, digital twin, world models.",
            "Agentic software factory: spec-driven development, SDLC.",
        ),
        "alt": "sica — Data and AI consultant: computer vision, digital twin, world models, agentic software factory",
        "autre": ("VERSION FRANÇAISE", "README.md"),
        "parcours": "EXPERIENCE",
        "usine": ("AGENTIC SOFTWARE FACTORY", "SPEC-DRIVEN DEVELOPMENT"),
        "renvoi": "SENT BACK",
        "etapes": [
            ("NEED", "sources, decisions"),
            ("SPECIFICATION", "use cases, contracts"),
            ("AGENTS", "write, check"),
            ("HUMAN REVIEW", "accepts or sends back"),
            ("CODE", "back end, BFF, front end"),
        ],
        "projets": ("PROJECTS", "REPOSITORIES"),
        "outils": [
            "Computer Vision",
            "Digital Twin",
            "World Models",
            "Spec-Driven Development",
            "Agentic SDLC",
            "PyTorch",
            "React",
        ],
        "texte": ("Text version", "Experience", "Agentic software factory", "Projects"),
    },
}

# (période, étiquette, {langue: (titre, description)})
PARCOURS = [
    (
        "2026 —",
        "AGENTS / MCP",
        {
            "fr": (
                "Rétro-documentation d’un système d’information",
                "30 millions de lignes de code, 280 000 fichiers, 18 langages. Pipeline d’analyse de code exposé en MCP, développé avec des agents spécialisés.",
            ),
            "en": (
                "Legacy system retro-documentation",
                "30 million lines of code, 280,000 files, 18 languages. Code analysis pipeline exposed over MCP, built with specialised agents.",
            ),
        },
    ),
    (
        "2026 —",
        "SPEC-DRIVEN DEV / SDLC",
        {
            "fr": (
                "Usine agentique",
                "Spec-driven development : des agents rédigent et vérifient les spécifications qui alimentent le SDLC, avec revue humaine.",
            ),
            "en": (
                "Agentic software factory",
                "Spec-driven development: agents write and check the specifications that feed the SDLC, under human review.",
            ),
        },
    ),
    (
        "2025 — 2026",
        "COMPUTER VISION",
        {
            "fr": (
                "Computer vision industrielle",
                "Détection de corrosion sur images : extraction de ROI, détection, post-traitement, règles métier. Interface React pour expliquer le pipeline.",
            ),
            "en": (
                "Industrial computer vision",
                "Corrosion detection on images: ROI extraction, detection, post-processing, business rules. React interface to explain the pipeline.",
            ),
        },
    ),
    (
        "2025",
        "DIFFUSION",
        {
            "fr": (
                "Stage R&D, Confiance.ai",
                "Génération d’images par diffusion pour entraîner des classifieurs, protocole d’évaluation Trustworthy AI.",
            ),
            "en": (
                "R&D internship, Confiance.ai",
                "Diffusion-based image generation to train classifiers, Trustworthy AI evaluation protocol.",
            ),
        },
    ),
    (
        "2024",
        "NLP",
        {
            "fr": (
                "DGAC",
                "ORIA, assistant local pour les tickets informatiques et RH : recherche sémantique et génération de réponses.",
            ),
            "en": (
                "DGAC",
                "ORIA, a local assistant for IT and HR tickets: semantic search and answer generation.",
            ),
        },
    ),
]

# (dépôt, techniques, année, {langue: description})
PROJETS = [
    (
        "jepa-demo",
        "NEXT.JS / PYTHON",
        "2026",
        {
            "fr": "Démonstrateur interactif de JEPA : masquage, espace latent, world model et agents en simulation.",
            "en": "Interactive JEPA demonstrator: masking, latent space, world model and agents in simulation.",
        },
    ),
    (
        "immo_diffusion",
        "NEXT.JS / FASTAPI",
        "2026",
        {
            "fr": "Génère la projection d’un bien immobilier à partir d’une photo et la compare à l’original.",
            "en": "Generates a projection of a property from a photo and compares it with the original.",
        },
    ),
    (
        "pulse-ai",
        "SWIFTUI / FASTAPI",
        "2026",
        {
            "fr": "Application iOS de veille technique en IA.",
            "en": "iOS app for AI technical watch.",
        },
    ),
    (
        "PATHFINDER.ai",
        "TYPESCRIPT",
        "2025",
        {
            "fr": "Recherche de stages à partir d’un CV, avec lettre de motivation générée.",
            "en": "Internship search from a résumé, with a generated cover letter.",
        },
    ),
    (
        "Blob_IA",
        "JAVASCRIPT",
        "2025",
        {
            "fr": "Calcul d’itinéraires dans Paris : Dijkstra comparé à un algorithme inspiré du blob.",
            "en": "Route planning in Paris: Dijkstra compared with a slime-mould-inspired algorithm.",
        },
    ),
    (
        "Graph_Scheduling",
        "TYPESCRIPT",
        "2025",
        {
            "fr": "Visualisation de graphes d’ordonnancement et détection de circuits.",
            "en": "Scheduling graph visualisation and cycle detection.",
        },
    ),
    (
        "DataCamp_",
        "PYTHON",
        "2023",
        {
            "fr": "Classification d’images de l’œil pour la détection de cancer.",
            "en": "Eye image classification for cancer detection.",
        },
    ),
    (
        "rubiks-cube",
        "PYTHON",
        "2024",
        {
            "fr": "Simulateur et solveur de Rubik’s Cube.",
            "en": "Rubik’s Cube simulator and solver.",
        },
    ),
]

CSS = (
    ".f{fill:none;stroke-width:1;stroke-dasharray:1;animation:tirer 1.6s cubic-bezier(.65,.05,0,1) both}"
    ".r{animation:venir 1.2s cubic-bezier(.19,1,.22,1) both}"
    ".p{animation:paraitre 1.2s ease both}"
    ".v{animation:battre 2.6s ease-in-out infinite}"
    ".g{animation:glisser 4.5s ease-in-out infinite alternate}"
    "@keyframes tirer{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
    "@keyframes venir{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}"
    "@keyframes paraitre{from{opacity:0}to{opacity:1}}"
    "@keyframes battre{50%{opacity:.25}}"
    "@keyframes glisser{from{transform:translateX(-24px)}to{transform:translateX(24px)}}"
    "@media (prefers-reduced-motion:reduce){.f,.r,.p,.v,.g{animation:none!important}}"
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
        span = face.width(text, size, tracking) - tracking
        if anchor == "end":
            x -= span
        elif anchor == "middle":
            x -= span / 2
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


def langue(theme, faces, lang):
    c = THEMES[theme]
    label = TEXTES[lang]["autre"][0]
    sheet = Sheet(theme, 44, label.capitalize())
    sheet.text(faces["mono"], label, 13, X1 - 26, 28, c["ink2"], 2, "end")
    sheet.body.append(
        f'<path fill="none" stroke="{c["ink2"]}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round" d="M{X1 - 16} 23.5H{X1}M{X1 - 5} 18.5L{X1} 23.5L{X1 - 5} 28.5"/>'
    )
    return sheet.render()


def ouverture(theme, faces, lang):
    c, t = THEMES[theme], TEXTES[lang]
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

    sheet = Sheet(theme, bottom + 214, t["alt"])
    sheet.text(faces["mono"], "SICA", 14, X0, 42, c["ink"], 2.2, attrs=' class="p"')
    sheet.text(faces["mono"], t["role"], 14, X1, 42, c["ink2"], 2.2, "end", ' class="p"')
    sheet.rule(62)

    gy, gh = top - 40, word_h + 80
    matrix = "0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0"
    seeds = ";".join(
        str(n) for n in (3, 17, 5, 23, 8, 29, 2, 19, 13, 31, 7, 27, 4, 21, 9, 25, 6, 11)
    )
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

    for i, line in enumerate(t["lignes"]):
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


def parcours(theme, faces, lang):
    c, t = THEMES[theme], TEXTES[lang]
    rows, y = [], 96
    for period, tag, texts in PARCOURS:
        title, desc = texts[lang]
        lines = faces["texte"].wrap(desc, 21, 720)
        rows.append((y, period, title, lines, tag))
        y += 92 + len(lines) * 31 + 44
    label = (
        t["texte"][1]
        + " : "
        + " ; ".join(f"{p} {x[lang][0]}. {x[lang][1]}" for p, _, x in PARCOURS)
    )
    sheet = Sheet(theme, y + 10, label)
    sheet.text(faces["mono"], t["parcours"], 14, X0, 42, c["ink"], 2.2, attrs=' class="p"')
    sheet.text(faces["mono"], "2024 — 2026", 14, X1, 42, c["ink2"], 2.2, "end", ' class="p"')
    for i, (top, period, title, lines, tag) in enumerate(rows):
        delay = 0.15 + i * 0.12
        sheet.rule(top - 34, delay=delay)
        sheet.body.append(f'<g class="r" style="animation-delay:{delay + 0.2:.2f}s">')
        if period.endswith("—"):
            sheet.body.append(
                f'<circle class="v" cx="{X0 + 5}" cy="{top + 21}" r="5" fill="{c["accent"]}" stroke="{c["bord"]}" stroke-width="1"/>'
            )
            sheet.text(faces["mono"], period, 14, X0 + 22, top + 26, c["ink"], 1.6)
        else:
            sheet.text(faces["mono"], period, 14, X0, top + 26, c["ink2"], 1.6)
        sheet.text(faces["mono"], tag, 12, X0, top + 56, c["ink2"], 1.4)
        sheet.text(faces["titre"], title, 33, 300, top + 30, c["ink"], 0.2)
        for n, line in enumerate(lines):
            sheet.text(faces["texte"], line, 21, 300, top + 76 + n * 31, c["ink2"], 0.15)
        sheet.body.append("</g>")
    sheet.rule(y - 34, delay=0.15 + len(rows) * 0.12)
    return sheet.render()


def usine(theme, faces, lang):
    """Le circuit de l'usine agentique : un point parcourt la chaîne et repasse par la revue."""
    c, t = THEMES[theme], TEXTES[lang]
    steps = t["etapes"]
    xs = [70, 335, 600, 865, 1130]
    y = 196
    sheet = Sheet(
        theme,
        330,
        f"{t['usine'][0].capitalize()} : " + " → ".join(name.lower() for name, _ in steps),
    )
    sheet.text(faces["mono"], t["usine"][0], 14, X0, 42, c["ink"], 2.2, attrs=' class="p"')
    sheet.text(faces["mono"], t["usine"][1], 14, X1, 42, c["ink2"], 2.2, "end", ' class="p"')
    sheet.rule(62)
    for i in range(len(xs) - 1):
        sheet.body.append(
            f'<path class="f" pathLength="1" stroke="{c["ink2"]}" style="animation-delay:{0.3 + i * 0.25:.2f}s" d="M{xs[i] + 11} {y}H{xs[i + 1] - 11}"/>'
        )
    # Boucle de renvoi : de la revue humaine vers la spécification.
    sheet.body.append(
        f'<path fill="none" stroke="{c["ink2"]}" stroke-width="1" stroke-dasharray="3 6" d="M{xs[3]} {y - 11}C{xs[3]} {y - 92} {xs[1]} {y - 92} {xs[1]} {y - 11}"/>'
        f'<path fill="none" stroke="{c["ink2"]}" stroke-width="1" stroke-linecap="round" stroke-linejoin="round" d="M{xs[1] - 5} {y - 19}L{xs[1]} {y - 11}L{xs[1] + 5} {y - 19}"/>'
    )
    sheet.text(
        faces["mono"], t["renvoi"], 12, (xs[1] + xs[3]) / 2, y - 80, c["ink2"], 1.6, "middle"
    )
    for i, ((name, detail), x) in enumerate(zip(steps, xs, strict=True)):
        anchor = "start" if i == 0 else "end" if i == len(xs) - 1 else "middle"
        tx = x - 10 if i == 0 else x + 10 if i == len(xs) - 1 else x
        sheet.body.append(f'<g class="r" style="animation-delay:{0.3 + i * 0.25:.2f}s">')
        sheet.body.append(
            f'<circle cx="{x}" cy="{y}" r="10" fill="none" stroke="{c["ink"]}" stroke-width="1.2"/>'
        )
        sheet.text(faces["mono"], name, 13, tx, y + 44, c["ink"], 1.8, anchor)
        sheet.text(faces["texte"], detail, 18, tx, y + 72, c["ink2"], 0.15, anchor)
        sheet.body.append("</g>")
    route = f"M{xs[0]} {y}H{xs[3]}V{y - 11}C{xs[3]} {y - 92} {xs[1]} {y - 92} {xs[1]} {y - 11}V{y}H{xs[4]}"
    sheet.body.append(
        f'<circle r="6.5" fill="{c["accent"]}" stroke="{c["bord"]}" stroke-width="1">'
        f'<animateMotion dur="11s" repeatCount="indefinite" path="{route}"/></circle>'
    )
    return sheet.render()


def entete(theme, faces, left, right):
    c = THEMES[theme]
    sheet = Sheet(theme, 84, left.capitalize())
    sheet.text(faces["mono"], left, 14, X0, 52, c["ink"], 2.2, attrs=' class="p"')
    sheet.text(faces["mono"], right, 14, X1, 52, c["ink2"], 2.2, "end", ' class="p"')
    return sheet.render()


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def vignette(name, c):
    """Petit dessin au trait (132 × 132) propre à chaque projet."""
    ink, line, faint, accent, edge = c["ink"], c["ink2"], c["trait"], c["accent"], c["bord"]
    dot = f'fill="{accent}" stroke="{edge}" stroke-width="1"'
    out = []
    if name == "jepa-demo":
        masked = {(0, 4), (1, 1), (1, 5), (4, 0), (4, 2), (5, 4), (0, 1), (3, 0), (5, 1)}
        target = [(2, 3), (2, 4), (3, 3), (3, 4)]
        for r in range(6):
            for k in range(6):
                x, y = k * 22 + 1, r * 22 + 1
                if (r, k) in target:
                    delay = target.index((r, k)) * 0.35
                    out.append(
                        f'<rect class="v" style="animation-delay:{delay:.2f}s" x="{x}" y="{y}" width="18" height="18" rx="2" {dot}/>'
                    )
                elif (r, k) in masked:
                    out.append(
                        f'<rect x="{x}" y="{y}" width="18" height="18" rx="2" fill="{faint}" stroke="none"/>'
                    )
                else:
                    out.append(
                        f'<rect x="{x}" y="{y}" width="18" height="18" rx="2" stroke="{faint}"/>'
                    )
    elif name == "immo_diffusion":
        out.append(f'<rect x="1" y="12" width="130" height="108" rx="3" stroke="{faint}"/>')
        out.append(f'<path stroke="{line}" d="M24 98V58L52 36L80 58V98ZM46 98V76H58V98"/>')
        out.append(f'<path stroke="{line}" stroke-dasharray="3 4" d="M80 98V66H110V98Z"/>')
        out.append(
            f'<g class="g"><path stroke="{ink}" d="M66 12V120"/><circle cx="66" cy="66" r="5.5" {dot}/></g>'
        )
    elif name == "pulse-ai":
        out.append(f'<rect x="36" y="4" width="60" height="124" rx="11" stroke="{line}"/>')
        out.append(f'<path stroke="{ink}" d="M45 58H56L62 42L70 76L76 58H86"/>')
        out.append(f'<path stroke="{faint}" d="M45 92H87M45 104H74"/>')
        out.append(f'<circle class="v" cx="86" cy="58" r="4.5" {dot}/>')
    elif name == "PATHFINDER.ai":
        out.append(f'<rect x="6" y="22" width="52" height="72" rx="3" stroke="{line}"/>')
        out.append(f'<path stroke="{faint}" d="M15 38H49M15 50H49M15 62H38"/>')
        out.append(f'<path stroke="{line}" stroke-dasharray="3 4" d="M58 58C82 58 78 90 96 90"/>')
        out.append(
            f'<circle cx="110" cy="90" r="15" stroke="{line}"/><circle class="v" cx="110" cy="90" r="5.5" {dot}/>'
        )
    elif name in ("Blob_IA", "Graph_Scheduling"):
        if name == "Blob_IA":
            pts = [(12, 66), (40, 26), (46, 98), (76, 58), (84, 114), (108, 22), (120, 80)]
            edges = [(0, 1), (0, 2), (1, 3), (2, 3), (2, 4), (3, 5), (3, 6), (4, 6), (1, 5), (5, 6)]
            best = [0, 2, 3, 6]
        else:
            pts = [(10, 66), (48, 30), (48, 102), (88, 30), (88, 102), (124, 66)]
            edges = [(0, 1), (0, 2), (1, 3), (2, 4), (1, 4), (3, 5), (4, 5)]
            best = [0, 2, 4, 5]
        chosen = set(zip(best, best[1:], strict=False))
        for a, b in edges:
            on = (a, b) in chosen
            out.append(
                f'<path stroke="{ink if on else faint}" stroke-width="{1.8 if on else 1.2}" d="M{pts[a][0]} {pts[a][1]}L{pts[b][0]} {pts[b][1]}"/>'
            )
        for i, (x, y) in enumerate(pts):
            if i in best:
                delay = best.index(i) * 0.3
                out.append(
                    f'<circle class="v" style="animation-delay:{delay:.2f}s" cx="{x}" cy="{y}" r="6" {dot}/>'
                )
            else:
                out.append(f'<circle cx="{x}" cy="{y}" r="4.5" fill="{faint}" stroke="none"/>')
    elif name == "DataCamp_":
        out.append(f'<path stroke="{line}" d="M6 66Q66 8 126 66Q66 124 6 66Z"/>')
        out.append(f'<circle cx="66" cy="66" r="25" stroke="{line}"/>')
        out.append(f'<circle class="v" cx="66" cy="66" r="9" {dot}/>')
        out.append(
            f'<path stroke="{faint}" d="M0 30H14M118 30H132M0 102H14M118 102H132M0 30V44M132 30V44M0 102V88M132 102V88"/>'
        )
    elif name == "rubiks-cube":
        top, right, low_r, low, low_l, left, mid = (
            (66, 12),
            (112, 39),
            (112, 93),
            (66, 120),
            (20, 93),
            (20, 39),
            (66, 66),
        )
        quads = [(left, top, right, mid), (left, mid, low, low_l), (mid, right, low_r, low)]
        a, b, d, e = quads[0]
        cell = [
            lerp(lerp(a, b, u), lerp(e, d, u), v)
            for u, v in ((1 / 3, 1 / 3), (2 / 3, 1 / 3), (2 / 3, 2 / 3), (1 / 3, 2 / 3))
        ]
        out.append(
            f'<path class="v" {dot} d="M' + "L".join(f"{x:.1f} {y:.1f}" for x, y in cell) + 'Z"/>'
        )
        for p, q, r, s in quads:
            out.append(
                f'<path stroke="{line}" d="M'
                + "L".join(f"{x} {y}" for x, y in (p, q, r, s))
                + 'Z"/>'
            )
            for k in (1 / 3, 2 / 3):
                m, n = lerp(p, q, k), lerp(s, r, k)
                u, v = lerp(p, s, k), lerp(q, r, k)
                out.append(
                    f'<path stroke="{faint}" d="M{m[0]:.1f} {m[1]:.1f}L{n[0]:.1f} {n[1]:.1f}M{u[0]:.1f} {u[1]:.1f}L{v[0]:.1f} {v[1]:.1f}"/>'
                )
    return "".join(out)


def carte(theme, faces, projet, column, order, lang):
    c = THEMES[theme]
    name, tech, year, descs = projet
    desc = descs[lang]
    x0, x1 = (36, 588) if column == 0 else (12, 564)
    lines = faces["texte"].wrap(desc, 21, x1 - x0 - 176)
    sheet = Sheet(theme, 284, f"{name} — {desc}", width=600)
    delay = 0.1 + order * 0.08
    sheet.rule(14, x0, x1, delay)
    sheet.body.append(f'<g class="r" style="animation-delay:{delay + 0.2:.2f}s">')
    sheet.text(faces["mono"], f"{tech}  —  {year}", 13, x0, 48, c["ink2"], 1.6)
    ax, ay = x1 - 30, 28
    sheet.body.append(
        f'<circle cx="{ax + 14}" cy="{ay + 14}" r="15" fill="{c["accent"]}" stroke="{c["bord"]}" stroke-width="1"/>'
        f'<path fill="none" stroke="#17191B" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" '
        f'd="M{ax + 9} {ay + 19}L{ax + 19} {ay + 9}M{ax + 11} {ay + 9}H{ax + 19}V{ay + 17}"/>'
    )
    size = 44
    while faces["fin"].width(name, size) > x1 - x0 - 168:
        size -= 1
    sheet.text(faces["fin"], name, size, x0 - 2, 128, c["ink"], 0.4)
    for n, line in enumerate(lines):
        sheet.text(faces["texte"], line, 21, x0, 174 + n * 30, c["ink2"], 0.15)
    sheet.body.append(
        f'<g transform="translate({x1 - 134} 106)" fill="none" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round">{vignette(name, c)}</g></g>'
    )
    return sheet.render()


def pied(theme, faces, lang):
    c, tools = THEMES[theme], TEXTES[lang]["outils"]
    sheet = Sheet(theme, 250, ", ".join(tools))
    sheet.rule(14)
    line = " — ".join(tools) + " — "
    span = faces["fin"].width(line, 96, 1)
    sheet.extra_defs.append(
        f'<clipPath id="fenetre"><rect x="{X0}" y="30" width="{X1 - X0}" height="140"/></clipPath>'
    )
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


def write_readme(path, lang, names):
    t = TEXTES[lang]

    def picture(key, alt, width="100%"):
        return (
            f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{names[key, lang, "sombre"]}">'
            f'<img src="assets/{names[key, lang, "clair"]}" width="{width}" alt="{html.escape(alt)}"></picture>'
        )

    steps = " → ".join(name.lower() for name, _ in t["etapes"])
    parts = [
        f'<a href="{t["autre"][1]}">{picture("langue", t["autre"][0].capitalize())}</a>',
        picture("ouverture", t["alt"]),
        picture("parcours", t["texte"][1]),
        picture("usine", f"{t['texte'][2]} : {steps}"),
        picture("projets", t["texte"][3]),
    ]
    for i in range(0, len(PROJETS), 2):
        parts.append(
            "".join(
                f'<a href="{REPO}/{name}">{picture("carte-" + slug(name), f"{name} — {descs[lang]}", "49.9%")}</a>'
                for name, _, _, descs in PROJETS[i : i + 2]
            )
        )
    parts.append(picture("pied", ", ".join(t["outils"])))

    text = [f"<details>\n<summary>{t['texte'][0]}</summary>", "", f"**{t['texte'][1]}**", ""]
    text += [f"- **{period}** {x[lang][0]}. {x[lang][1]}" for period, _, x in PARCOURS]
    text += ["", f"**{t['texte'][2]}**", "", f"- {steps}", "", f"**{t['texte'][3]}**", ""]
    text += [f"- [{name}]({REPO}/{name}) — {descs[lang]}" for name, _, _, descs in PROJETS]
    text += ["", "</details>"]
    parts.append("\n".join(text))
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
    root = Path(__file__).resolve().parent.parent
    out = root / "assets"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.svg"):
        old.unlink()
    names = {}
    for lang, t in TEXTES.items():
        for theme in THEMES:
            files = {
                "langue": langue(theme, faces, lang),
                "ouverture": ouverture(theme, faces, lang),
                "parcours": parcours(theme, faces, lang),
                "usine": usine(theme, faces, lang),
                "projets": entete(
                    theme, faces, t["projets"][0], f"{len(PROJETS)} {t['projets'][1]}"
                ),
                "pied": pied(theme, faces, lang),
            }
            for i, projet in enumerate(PROJETS):
                files[f"carte-{slug(projet[0])}"] = carte(theme, faces, projet, i % 2, i, lang)
            for key, content in files.items():
                mark = hashlib.sha256(content.encode()).hexdigest()[:6]
                names[key, lang, theme] = f"{key}-{lang}-{theme}-{mark}.svg"
                (out / names[key, lang, theme]).write_text(content, encoding="utf-8")
    write_readme(root / "README.md", "fr", names)
    write_readme(root / "README.en.md", "en", names)
    total = sum(f.stat().st_size for f in out.glob("*.svg"))
    print(f"{len(list(out.glob('*.svg')))} fichiers, {total // 1024} Ko")


if __name__ == "__main__":
    main()
