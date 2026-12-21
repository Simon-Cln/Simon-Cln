"""Dessine toutes les pièces du profil en SVG animé (français et anglais, clair et sombre).

Le texte est converti en tracés : aucun service ni police externe, rendu identique partout.
Les fichiers portent une empreinte de leur contenu, pour qu'un navigateur ne garde pas une
ancienne version en cache. Le script écrit aussi README.md et README.en.md.

Usage : uv run --with fonttools --with brotli python outils/profil.py ARCHIVO.woff2 B612MONO.woff2
"""

# ruff: noqa: E501
import hashlib
import html
import math
import random
import re
import sys
import zlib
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
        "sur": "#17191B",
    },
    "sombre": {
        "ink": "#ECECE8",
        "ink2": "#94989D",
        "trait": "#30353B",
        "accent": "#DDF45B",
        "bord": "none",
        "sur": "#17191B",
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
            ("CODE", "back, BFF, front"),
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


def wobble(rng, pts, amp=0.9, step=8.0):
    """Points intermédiaires légèrement déplacés le long d'une ligne brisée : le tremblé de la main."""
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:], strict=False):
        length = math.hypot(x1 - x0, y1 - y0) or 1.0
        nx, ny = -(y1 - y0) / length, (x1 - x0) / length
        bow = rng.uniform(-amp, amp)
        steps = max(2, int(length / step))
        for i in range(steps):
            t = i / steps
            off = bow * math.sin(math.pi * t) + rng.uniform(-amp, amp) * 0.35
            out.append((x0 + (x1 - x0) * t + nx * off, y0 + (y1 - y0) * t + ny * off))
    out.append((pts[-1][0] + rng.uniform(-amp, amp) * 0.4, pts[-1][1] + rng.uniform(-amp, amp) * 0.4))
    return out


def smooth(pts):
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for a, b in zip(pts[1:], pts[2:], strict=False):
        d += f"Q{a[0]:.1f} {a[1]:.1f} {(a[0] + b[0]) / 2:.1f} {(a[1] + b[1]) / 2:.1f}"
    return d + f"L{pts[-1][0]:.1f} {pts[-1][1]:.1f}"


def stroke(rng, a, b, amp=0.8, over=2.4):
    """Un trait tiré à la main : il tremble un peu et dépasse légèrement à chaque bout."""
    length = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    s, e = rng.uniform(0, over), rng.uniform(0, over)
    return smooth(wobble(rng, [(a[0] - ux * s, a[1] - uy * s), (b[0] + ux * e, b[1] + uy * e)], amp))


def sketch(rng, pts, closed=False, **options):
    pairs = list(zip(pts, pts[1:], strict=False)) + ([(pts[-1], pts[0])] if closed else [])
    return "".join(stroke(rng, a, b, **options) for a, b in pairs)


def ring(rng, cx, cy, r, amp=0.7):
    """Un cercle tracé d'un geste : pas tout à fait rond, et qui se referme en se recouvrant."""
    start = rng.uniform(0, math.tau)
    turn = math.tau + rng.uniform(0.25, 0.5)
    drift = rng.uniform(-amp, amp)
    pts = []
    for i in range(21):
        t = i / 20
        radius = r + drift * math.sin(t * math.tau) + rng.uniform(-amp, amp) * 0.4 + t * rng.uniform(0, amp)
        pts.append((cx + radius * math.cos(start + turn * t), cy + radius * math.sin(start + turn * t)))
    return smooth(pts)


def bend(rng, p0, p1, p2, p3, amp=0.7, steps=16):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        k = [(1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t**2, t**3]
        x = sum(w * p[0] for w, p in zip(k, (p0, p1, p2, p3), strict=True))
        y = sum(w * p[1] for w, p in zip(k, (p0, p1, p2, p3), strict=True))
        pts.append((x + rng.uniform(-amp, amp) * 0.5, y + rng.uniform(-amp, amp) * 0.5))
    return smooth(pts)


def hatch(rng, a, b, c, d, n=5):
    """Hachures en zigzag entre le côté a-b et le côté d-c d'un quadrilatère."""
    pts = []
    for i in range(n + 1):
        t = min(1.0, max(0.0, i / n + rng.uniform(-0.04, 0.04)))
        pts.append(lerp(a, b, t) if i % 2 == 0 else lerp(d, c, t))
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def inset(a, b, c, d, k=0.14):
    center = ((a[0] + b[0] + c[0] + d[0]) / 4, (a[1] + b[1] + c[1] + d[1]) / 4)
    return [lerp(p, center, k) for p in (a, b, c, d)]


def usine(theme, faces, lang):
    """Le circuit de l'usine agentique, dessiné comme un croquis de carnet."""
    c, t = THEMES[theme], TEXTES[lang]
    rng = random.Random(42)
    steps = t["etapes"]
    xs = [70, 335, 600, 865, 1130]
    y = 196
    sheet = Sheet(theme, 330, f"{t['usine'][0].capitalize()} : " + " → ".join(name.lower() for name, _ in steps))
    sheet.text(faces["mono"], t["usine"][0], 14, X0, 42, c["ink"], 2.2, attrs=' class="p"')
    sheet.text(faces["mono"], t["usine"][1], 14, X1, 42, c["ink2"], 2.2, "end", ' class="p"')
    sheet.rule(62)
    pen = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    for i in range(len(xs) - 1):
        a, b = (xs[i] + 15, y), (xs[i + 1] - 17, y)
        head = stroke(rng, b, (b[0] - 10, y - 6), 0.4, 1) + stroke(rng, b, (b[0] - 10, y + 6), 0.4, 1)
        sheet.body.append(
            f'<path class="f" pathLength="1" {pen} stroke="{c["ink2"]}" style="animation-delay:{0.3 + i * 0.25:.2f}s;stroke-width:1.2" d="{stroke(rng, a, b, 1.3, 1)}"/>'
            f'<path {pen} stroke="{c["ink2"]}" stroke-width="1.2" d="{head}"/>'
        )
    # Boucle de renvoi : de la revue humaine vers la spécification.
    back = bend(rng, (xs[3], y - 15), (xs[3], y - 96), (xs[1], y - 96), (xs[1], y - 17), 1.2, 26)
    tip = (xs[1], y - 15)
    head = stroke(rng, tip, (tip[0] - 6, tip[1] - 10), 0.4, 1) + stroke(rng, tip, (tip[0] + 6, tip[1] - 10), 0.4, 1)
    sheet.body.append(
        f'<path {pen} stroke="{c["ink2"]}" stroke-width="1.1" stroke-dasharray="5 6" d="{back}"/>'
        f'<path {pen} stroke="{c["ink2"]}" stroke-width="1.1" d="{head}"/>'
    )
    sheet.text(faces["mono"], t["renvoi"], 12, (xs[1] + xs[3]) / 2, y - 86, c["ink2"], 1.6, "middle")
    for i, ((name, detail), x) in enumerate(zip(steps, xs, strict=True)):
        anchor = "start" if i == 0 else "end" if i == len(xs) - 1 else "middle"
        tx = x - 10 if i == 0 else x + 10 if i == len(xs) - 1 else x
        sheet.body.append(f'<g class="r" style="animation-delay:{0.3 + i * 0.25:.2f}s">')
        sheet.body.append(
            f'<path {pen} stroke="{c["ink"]}" stroke-width="1.3" d="{ring(rng, x, y, 11)}"/>'
            f'<path {pen} stroke="{c["ink"]}" stroke-width="1" opacity=".4" d="{ring(rng, x, y, 11.6)}"/>'
        )
        if i == 3:  # la revue humaine, passée au surligneur
            half = faces["mono"].width(name, 13, 1.8) / 2 + 6
            swipe = smooth(wobble(rng, [(tx - half, y + 40), (tx + half, y + 38)], 1.4, 30))
            sheet.body.append(
                f'<path class="f" pathLength="1" {pen} stroke="{c["accent"]}" style="animation-delay:1.6s;stroke-width:17;stroke-linecap:butt" d="{swipe}"/>'
            )
            sheet.text(faces["mono"], name, 13, tx, y + 44, "#17191B", 1.8, anchor)
        else:
            sheet.text(faces["mono"], name, 13, tx, y + 44, c["ink"], 1.8, anchor)
        sheet.text(faces["texte"], detail, 18, tx, y + 72, c["ink2"], 0.15, anchor)
        sheet.body.append("</g>")
    route = f"M{xs[0]} {y}H{xs[3]}V{y - 15}C{xs[3]} {y - 96} {xs[1]} {y - 96} {xs[1]} {y - 17}V{y}H{xs[4]}"
    sheet.body.append(
        f'<circle r="6" fill="{c["accent"]}" stroke="{c["bord"]}" stroke-width="1">'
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
    """Croquis (132 × 132) propre à chaque projet : traits tirés à la main, jaune au surligneur."""
    rng = random.Random(zlib.crc32(name.encode()))
    ink, line, faint, accent, dark = c["ink"], c["ink2"], c["trait"], c["accent"], c["sur"]
    out = []

    def pen(d, colour=line, width=1.15, extra=""):
        out.append(f'<path stroke="{colour}" stroke-width="{width}" {extra} d="{d}"/>')

    def twice(make, colour=line, width=1.15):
        pen(make(), colour, width)
        pen(make(), colour, width * 0.85, 'opacity=".4"')

    def marker(d, width, delay=0.6, cap="butt"):
        out.append(
            f'<path class="f" pathLength="1" stroke="{accent}" style="animation-delay:{delay:.2f}s;stroke-width:{width};stroke-linecap:{cap}" d="{d}"/>'
        )

    if name == "jepa-demo":
        cell, ox = 24, 6
        corner = lambda r, k: (ox + k * cell, ox + r * cell)  # noqa: E731
        block = inset(corner(1, 2), corner(1, 4), corner(3, 4), corner(3, 2), 0.1)
        marker(hatch(rng, *block, n=9), 6.5, cap="round")
        for r, k in ((0, 0), (0, 3), (2, 0), (3, 1), (4, 3), (4, 4), (1, 0)):
            quad = inset(corner(r, k), corner(r, k + 1), corner(r + 1, k + 1), corner(r + 1, k), 0.16)
            pen(hatch(rng, *quad, n=4), line, 0.9, 'opacity=".6"')
        for i in range(6):
            pen(stroke(rng, corner(i, 0), corner(i, 5)), line)
            pen(stroke(rng, corner(0, i), corner(5, i)), line)
    elif name == "immo_diffusion":
        pen(stroke(rng, (6, 99), (126, 99), 1.2), faint)
        twice(lambda: sketch(rng, [(24, 98), (24, 58), (52, 35), (80, 58), (80, 98)]))
        pen(sketch(rng, [(46, 98), (46, 76), (58, 76), (58, 98)]), line)
        pen(sketch(rng, [(80, 66), (112, 66), (112, 98)]), line, 1.15, 'stroke-dasharray="4 4"')
        out.append('<g class="g">')
        marker(smooth(wobble(rng, [(66, 20), (66, 112)], 1.2, 30)), 9, 0.4)
        pen(stroke(rng, (66, 22), (66, 110), 0.9), dark, 1.3)
        out.append("</g>")
    elif name == "pulse-ai":
        frame = [(46, 5), (86, 5), (95, 14), (95, 118), (86, 127), (46, 127), (37, 118), (37, 14)]
        twice(lambda: smooth(wobble(rng, [*frame, frame[0], frame[1]], 0.6, 12)))
        marker(smooth(wobble(rng, [(43, 60), (89, 59)], 1.2, 30)), 13)
        pen(sketch(rng, [(45, 60), (56, 60), (62, 43), (70, 78), (76, 60), (87, 60)], amp=0.5, over=1), dark, 1.5)
        pen(stroke(rng, (45, 94), (87, 94)) + stroke(rng, (45, 106), (72, 106)), faint)
    elif name == "PATHFINDER.ai":
        twice(lambda: sketch(rng, [(8, 22), (56, 22), (56, 94), (8, 94)], closed=True))
        pen(stroke(rng, (16, 38), (48, 38)) + stroke(rng, (16, 50), (48, 50)) + stroke(rng, (16, 62), (37, 62)), faint)
        pen(bend(rng, (60, 58), (84, 58), (76, 90), (92, 90)), line, 1.15, 'stroke-dasharray="4 4"')
        marker(hatch(rng, (102, 84), (118, 84), (118, 96), (102, 96), n=5), 5, cap="round")
        twice(lambda: ring(rng, 110, 90, 15))
    elif name in ("Blob_IA", "Graph_Scheduling"):
        if name == "Blob_IA":
            pts = [(12, 66), (40, 26), (46, 98), (76, 58), (84, 114), (108, 22), (120, 80)]
            edges = [(0, 1), (0, 2), (1, 3), (2, 3), (2, 4), (3, 5), (3, 6), (4, 6), (1, 5), (5, 6)]
            best = [0, 2, 3, 6]
        else:
            pts = [(10, 66), (48, 30), (48, 102), (88, 30), (88, 102), (124, 66)]
            edges = [(0, 1), (0, 2), (1, 3), (2, 4), (1, 4), (3, 5), (4, 5)]
            best = [0, 2, 4, 5]
        marker(smooth(wobble(rng, [pts[i] for i in best], 1.2, 30)), 9, cap="round")
        chosen = set(zip(best, best[1:], strict=False))
        for a, b in edges:
            if (a, b) in chosen:
                pen(stroke(rng, pts[a], pts[b], 0.7, 0), dark, 1.5)
            else:
                pen(stroke(rng, pts[a], pts[b], 0.9, 0), line, 1, 'opacity=".55"')
        for i, (x, y) in enumerate(pts):
            pen(ring(rng, x, y, 5 if i in best else 3.6, 0.5), dark if i in best else line, 1.3 if i in best else 1)
    elif name == "DataCamp_":
        twice(lambda: bend(rng, (6, 66), (40, 12), (92, 12), (126, 66)))
        pen(bend(rng, (6, 66), (40, 116), (92, 116), (126, 66)), line)
        for x, y, dx, dy in ((34, 34, -5, -9), (52, 25, -2, -10), (72, 24, 2, -10), (92, 31, 5, -9)):
            pen(stroke(rng, (x, y), (x + dx, y + dy), 0.3, 0), line)
        marker(hatch(rng, (57, 59), (75, 59), (75, 74), (57, 74), n=6), 5, cap="round")
        twice(lambda: ring(rng, 66, 66, 24))
        pen(ring(rng, 66, 66, 10, 0.5), dark, 1.3)
    elif name == "rubiks-cube":
        top, right, low_r, low, low_l, left, mid = (66, 12), (112, 39), (112, 93), (66, 120), (20, 93), (20, 39), (66, 66)
        quads = [(left, top, right, mid), (left, mid, low, low_l), (mid, right, low_r, low)]
        a, b, d, e = quads[0]
        cell = [lerp(lerp(a, b, u), lerp(e, d, u), v) for u, v in ((1 / 3, 1 / 3), (2 / 3, 1 / 3), (2 / 3, 2 / 3), (1 / 3, 2 / 3))]
        marker(hatch(rng, *inset(*cell, 0.12), n=6), 4, cap="round")
        for p, q, r, s in quads:
            pen(sketch(rng, [p, q, r, s], closed=True, amp=0.6), line)
            for k in (1 / 3, 2 / 3):
                pen(stroke(rng, lerp(p, q, k), lerp(s, r, k), 0.5, 0) + stroke(rng, lerp(p, s, k), lerp(q, r, k), 0.5, 0), line, 0.9, 'opacity=".5"')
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
