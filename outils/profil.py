"""Dessine toutes les pièces du profil en SVG animé (français et anglais, clair et sombre).

Le texte est converti en tracés : aucun service ni police externe, rendu identique partout.
Les fichiers portent une empreinte de leur contenu, pour qu'un navigateur ne garde pas une
ancienne version en cache. Le script écrit aussi README.md et README.en.md.

Usage : uv run --with fonttools --with brotli python outils/profil.py INSTRUMENTSANS.woff2 GEISTMONO.woff2
(Instrument Sans variable avec les axes wght et wdth, Geist Mono variable.)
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

# « ciel » : fond peint (couleur de base, puis six taches), dans les tons de l'accent.
THEMES = {
    "clair": {
        "ink": "#1D1D1F",
        "ink2": "#6E6E73",
        "faint": "#A1A1A6",
        "trait": "#E2E2DF",
        "accent": "#DDF45B",
        "bord": "#A9BF2C",
        "sur": "#1D1D1F",
        "ciel": ("#E6F38F", ["#FBFDE6", "#DDF45B", "#CBE79A", "#FFF7C4", "#BDE5CC", "#F3F9C0"]),
        "mot": "#1D1D1F",
        "point": "#FFFFFF",
    },
    "sombre": {
        "ink": "#F2F2F0",
        "ink2": "#9A9CA8",
        "faint": "#6B6D7A",
        "trait": "#2B2F36",
        "accent": "#DDF45B",
        "bord": "none",
        "sur": "#1D1D1F",
        "ciel": ("#14170D", ["#2B3212", "#4B5718", "#0D0F09", "#39421A", "#1E2921", "#5A671C"]),
        "mot": "#F2F2F0",
        "point": "#DDF45B",
    },
}

TEXTES = {
    "fr": {
        "role": "CONSULTANT DATA & IA",
        "titre": ("Consultant", "Data & IA."),
        "lignes": (
            "Computer vision, digital twin, world models.",
            "Usine agentique : spec-driven development, SDLC.",
        ),
        "alt": "sica — consultant Data et IA : computer vision, digital twin, world models, usine agentique",
        "autre": ("ENGLISH VERSION", "README.en.md"),
        "parcours": "PARCOURS",
        "usine": ("USINE AGENTIQUE", "SPEC-DRIVEN DEVELOPMENT"),
        "regle": "LA REVUE PEUT RENVOYER À LA SPÉCIFICATION",
        "capture": "capture du projet",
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
        "titre": ("Data & AI", "consultant."),
        "lignes": (
            "Computer vision, digital twin, world models.",
            "Agentic software factory: spec-driven development, SDLC.",
        ),
        "alt": "sica — Data and AI consultant: computer vision, digital twin, world models, agentic software factory",
        "autre": ("VERSION FRANÇAISE", "README.md"),
        "parcours": "EXPERIENCE",
        "usine": ("AGENTIC SOFTWARE FACTORY", "SPEC-DRIVEN DEVELOPMENT"),
        "regle": "THE REVIEW CAN SEND WORK BACK TO THE SPECIFICATION",
        "capture": "project screenshot",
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
        "ComputerVisionLesson",
        "REACT / FASTAPI",
        "2026",
        {
            "fr": "Chouette : plateforme locale pour apprendre la computer vision, le deep learning et la physical AI. Leçons, notebooks exécutés, checks de comportement, tuteur.",
            "en": "Chouette: a local platform to learn computer vision, deep learning and physical AI. Lessons, executed notebooks, behaviour checks, tutor.",
        },
    ),
    (
        "scan-defect-detection",
        "PYTHON / REACT",
        "2026",
        {
            "fr": "Détection de défauts sur de très grands scans avec très peu d’annotations : DINOv2 gelé, sonde linéaire, site local d’inspection.",
            "en": "Defect detection on very large scans with very few annotations: frozen DINOv2, linear probe, local inspection site.",
        },
    ),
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
        "immo-diffusion",
        "NEXT.JS / FASTAPI",
        "2026",
        {
            "fr": "Génère la projection d’un bien immobilier à partir d’une photo et la compare à l’original.",
            "en": "Generates a projection of a property from a photo and compares it with the original.",
        },
    ),
    (
        "pulse-ai",
        "SWIFTUI / REACT / FASTAPI",
        "2026",
        {
            "fr": "Veille technique en IA, sur iPhone et sur le web : briefs générés, score de pertinence par sujet.",
            "en": "AI technical watch, on iPhone and on the web: generated briefs, relevance score per topic.",
        },
    ),
    (
        "pathfinder",
        "TYPESCRIPT",
        "2025",
        {
            "fr": "Recherche de stages à partir d’un CV, avec lettre de motivation générée.",
            "en": "Internship search from a résumé, with a generated cover letter.",
        },
    ),
    (
        "blob-routing",
        "JAVASCRIPT",
        "2025",
        {
            "fr": "Calcul d’itinéraires dans Paris : Dijkstra comparé à un algorithme inspiré du blob.",
            "en": "Route planning in Paris: Dijkstra compared with a slime-mould-inspired algorithm.",
        },
    ),
    (
        "graph-scheduling",
        "TYPESCRIPT",
        "2025",
        {
            "fr": "Visualisation de graphes d’ordonnancement et détection de circuits.",
            "en": "Scheduling graph visualisation and cycle detection.",
        },
    ),
    (
        "retina-screen",
        "PYTHON",
        "2026",
        {
            "fr": "Dépistage de pathologies rétiniennes sur photo de fond d’œil : modèle multi-label, carte de chaleur, rapport.",
            "en": "Retinal disease screening on fundus photographs: multi-label model, heatmap, report.",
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
    (
        "assembly-simulator",
        "JAVA",
        "2023",
        {
            "fr": "Simulateur d’assembleur : unité arithmétique, mémoire, pile et exécution de programmes.",
            "en": "Assembly simulator: arithmetic unit, memory, stack and program execution.",
        },
    ),
    (
        "smith-waterman",
        "JAVA",
        "2023",
        {
            "fr": "Alignement local de séquences d’ADN par l’algorithme de Smith-Waterman.",
            "en": "Local DNA sequence alignment with the Smith-Waterman algorithm.",
        },
    ),
    (
        "semaphore-process",
        "JAVA",
        "2023",
        {
            "fr": "Synchronisation de processus par sémaphores : producteur et consommateur.",
            "en": "Process synchronisation with semaphores: producer and consumer.",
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


SERRE = -0.035  # approche des titres, en fraction du corps


def titre(sheet, faces, text, size, x, y, fill, anchor="start", attrs=""):
    """Un titre : Instrument Sans medium, approche serrée."""
    return sheet.text(faces["titre"], text, size, x, y, fill, SERRE * size, anchor, attrs)


def phrase(label):
    """« USINE AGENTIQUE » -> « Usine agentique »."""
    return label.capitalize()


def ciel(sheet, c, y, height, key):
    """Fond peint : des taches floues déplacées par du bruit, pour un effet de coups de pinceau."""
    base, taches = c["ciel"]
    sheet.extra_defs.append(
        f'<filter id="{key}d" x="-10%" y="-10%" width="120%" height="120%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.006 0.014" numOctaves="4" seed="11" result="a"/>'
        '<feDisplacementMap in="SourceGraphic" in2="a" scale="260" xChannelSelector="R" yChannelSelector="G" result="b"/>'
        '<feTurbulence type="fractalNoise" baseFrequency="0.035 0.11" numOctaves="3" seed="4" result="c"/>'
        '<feDisplacementMap in="b" in2="c" scale="46" xChannelSelector="G" yChannelSelector="B"/></filter>'
        f'<filter id="{key}f" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="38"/></filter>'
        f'<clipPath id="{key}c"><rect x="0" y="{y}" width="{W}" height="{height}"/></clipPath>'
    )
    formes = [(260, 0.2, 330, 0.21), (980, 0.8, 380, 0.27), (640, 0.6, 300, 0.3), (1010, 0.15, 260, 0.17), (140, 0.85, 320, 0.24), (560, 0.08, 280, 0.13)]
    ellipses = "".join(
        f'<ellipse cx="{cx}" cy="{y + fy * height:.0f}" rx="{rx}" ry="{ry * height:.0f}" fill="{fill}" opacity=".92"/>'
        for (cx, fy, rx, ry), fill in zip(formes, taches)
    )
    sheet.body.append(
        f'<g clip-path="url(#{key}c)" class="p"><rect x="0" y="{y}" width="{W}" height="{height}" fill="{base}"/>'
        f'<g filter="url(#{key}d)"><g filter="url(#{key}f)">{ellipses}</g></g></g>'
    )


def trait_vertical(sheet, x, y0, y1, delay=0.0):
    sheet.body.append(
        f'<path class="f" pathLength="1" stroke="{sheet.c["trait"]}" style="animation-delay:{delay:.2f}s" d="M{x:.0f} {y0:.0f}V{y1:.0f}"/>'
    )


def langue(theme, faces, lang):
    c = THEMES[theme]
    label = phrase(TEXTES[lang]["autre"][0])
    sheet = Sheet(theme, 44, label)
    sheet.text(faces["mono"], label, 16, X1 - 26, 29, c["ink2"], 0, "end")
    sheet.body.append(
        f'<path fill="none" stroke="{c["ink2"]}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round" d="M{X1 - 14} 29L{X1 - 4} 19M{X1 - 12} 19H{X1 - 4}V27"/>'
    )
    return sheet.render()


def ouverture(theme, faces, lang):
    c, t = THEMES[theme], TEXTES[lang]
    sheet = Sheet(theme, 724, t["alt"])

    # Bandeau : la marque à gauche, le rôle dans une case à droite.
    sheet.body.append(
        f'<circle class="v" cx="{X0 + 8}" cy="32" r="8" fill="{c["accent"]}" stroke="{c["bord"]}" stroke-width="1"/>'
    )
    titre(sheet, faces, "sica", 26, X0 + 28, 41, c["ink"], attrs=' class="p"')
    role = " ".join(t["titre"]).rstrip(".")
    left = X1 - faces["mono"].width(role, 16) - 36
    trait_vertical(sheet, left, 0, 64)
    sheet.text(faces["mono"], role, 16, X1, 38, c["ink2"], 0, "end", ' class="p"')
    sheet.rule(64, 0, W)

    # Le titre à gauche, les deux lignes de présentation à droite, alignées sur sa base.
    for i, line in enumerate(t["titre"]):
        y = 190 + i * 90
        sheet.extra_defs.append(f'<clipPath id="t{i}"><rect x="0" y="{y - 82}" width="{W}" height="104"/></clipPath>')
        sheet.body.append(f'<g clip-path="url(#t{i})">')
        titre(sheet, faces, line, 88, X0 - 3, y, c["ink"], attrs=f' class="l" style="animation-delay:{0.2 + i * 0.12:.2f}s"')
        sheet.body.append("</g>")
    lines = []
    for n, text in enumerate(t["lignes"]):
        lines += [(part, c["ink"] if n == 0 else c["ink2"]) for part in faces["texte"].wrap(text, 25, 440)]
    for n, (part, fill) in enumerate(lines):
        y = 280 - (len(lines) - 1 - n) * 37
        sheet.text(faces["texte"], part, 25, 716, y, fill, -0.2, attrs=' class="r" style="animation-delay:.5s"')
    sheet.rule(340, 0, W, 0.3)

    # Le ciel peint, avec le nom en grand. Le point du i prend la couleur de l'accent.
    ciel(sheet, c, 340, 384, "k")
    word = faces["titre"].font
    _, _, (bx0, by0, bx1, by1) = draw(word, "sica", 100, 0, 0, SERRE * 100)
    size = 100 * 430 / (bx1 - bx0)
    x = (W - 430) / 2 - bx0 * size / 100
    baseline = 340 + 192 + (by1 - by0) * size / 200 - by1 * size / 100
    s_path, x, _ = draw(word, "s", size, x, baseline, SERRE * size)
    i_path, x, _ = draw(word, "i", size, x, baseline, SERRE * size)
    ca_path, _, _ = draw(word, "ca", size, x, baseline, SERRE * size)
    stem, dot = split_dot(i_path)
    # Le point du i devient un disque, comme un astre dans le ciel peint.
    xs, ys = [], []
    for command, values in re.findall(r"([MLHVQC])([^MLHVQCZ]*)", dot):
        numbers = [float(v) for v in re.findall(r"-?[\d.]+", values)]
        if command == "H":
            xs += numbers
        elif command == "V":
            ys += numbers
        else:
            xs += numbers[0::2]
            ys += numbers[1::2]
    cx, cy, radius = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (max(xs) - min(xs)) * 0.62
    sheet.body.append(
        f'<g class="r" style="animation-delay:.6s"><path fill="{c["mot"]}" d="{s_path}{stem}{ca_path}"/>'
        f'<circle cx="{cx:.1f}" cy="{cy - radius * 0.2:.1f}" r="{radius:.1f}" fill="{c["point"]}"/></g>'
    )
    sheet.rule(724, 0, W, 0.4)
    sheet.css.append(
        ".l{transform-box:fill-box;animation:monter 1.3s cubic-bezier(.19,1,.22,1) both}"
        "@keyframes monter{from{transform:translateY(120%)}to{transform:none}}"
        "@media (prefers-reduced-motion:reduce){.l{animation:none}}"
    )
    return sheet.render()


def section(sheet, faces, left, right):
    """En-tête d'une partie : un titre à gauche, une précision en chasse fixe à droite, un trait dessous."""
    c = sheet.c
    titre(sheet, faces, left, 46, X0 - 2, 76, c["ink"], attrs=' class="p"')
    sheet.text(faces["mono"], right, 16, X1, 72, c["ink2"], 0, "end", ' class="p"')
    sheet.rule(112, 0, W)


def parcours(theme, faces, lang):
    c, t = THEMES[theme], TEXTES[lang]
    rows, y = [], 112
    for period, tag, texts in PARCOURS:
        title, desc = texts[lang]
        lines = faces["texte"].wrap(desc, 21, 800)
        rows.append((y, period, title, lines, tag))
        y += 96 + len(lines) * 31 + 22
    label = (
        t["texte"][1]
        + " : "
        + " ; ".join(f"{p} {x[lang][0]}. {x[lang][1]}" for p, _, x in PARCOURS)
    )
    sheet = Sheet(theme, y + 1, label)
    section(sheet, faces, phrase(t["parcours"]), "2024 — 2026")
    trait_vertical(sheet, 280, 112, y, 0.2)
    for i, (top, period, title, lines, tag) in enumerate(rows):
        delay = 0.15 + i * 0.12
        sheet.body.append(f'<g class="r" style="animation-delay:{delay + 0.2:.2f}s">')
        if period.endswith("—"):
            sheet.body.append(
                f'<circle class="v" cx="{X0 + 5}" cy="{top + 43}" r="5" fill="{c["accent"]}" stroke="{c["bord"]}" stroke-width="1"/>'
            )
            sheet.text(faces["mono"], period, 16, X0 + 22, top + 48, c["ink"])
        else:
            sheet.text(faces["mono"], period, 16, X0, top + 48, c["ink2"])
        sheet.text(faces["mono"], tag.lower(), 14, X0, top + 76, c["ink2"])
        titre(sheet, faces, title, 31, 316, top + 52, c["ink"])
        for n, line in enumerate(lines):
            sheet.text(faces["texte"], line, 21, 316, top + 96 + n * 31, c["ink2"], -0.1)
        sheet.body.append("</g>")
        sheet.rule(top + 96 + len(lines) * 31 + 22, 0, W, delay)
    return sheet.render()


def usine(theme, faces, lang):
    """L'usine agentique : cinq cases côte à côte, la revue humaine en couleur, et la règle dessous."""
    c, t = THEMES[theme], TEXTES[lang]
    steps = t["etapes"]
    names = [name.lower() for name, _ in steps]
    sheet = Sheet(theme, 372, f"{phrase(t['usine'][0])} : " + " → ".join(names) + f". {phrase(t['regle'])}.")
    section(sheet, faces, phrase(t["usine"][0]), t["usine"][1].lower())
    cell, top, bottom = W / len(steps), 112, 312
    for i, (name, detail) in enumerate(steps):
        x = i * cell
        mine = c["sur"] if i == 3 else c["ink"]
        sheet.body.append(f'<g class="r" style="animation-delay:{0.2 + i * 0.12:.2f}s">')
        if i == 3:  # la revue humaine, seule étape en couleur
            sheet.body.append(f'<rect x="{x:.0f}" y="{top}" width="{cell:.0f}" height="{bottom - top}" fill="{c["accent"]}"/>')
        sheet.text(faces["mono"], f"0{i + 1}", 15, x + X0, top + 44, mine if i == 3 else c["ink2"])
        titre(sheet, faces, phrase(name), 27, x + X0, top + 112, mine)
        for n, line in enumerate(faces["texte"].wrap(detail, 18, cell - X0 - 16)):
            sheet.text(faces["texte"], line, 18, x + X0, top + 146 + n * 25, mine if i == 3 else c["ink2"], -0.1)
        sheet.body.append("</g>")
        if i:
            trait_vertical(sheet, x, top, bottom, 0.2 + i * 0.1)
    sheet.rule(bottom, 0, W, 0.6)
    sheet.text(faces["mono"], phrase(t["regle"]) + ".", 16, X0, bottom + 38, c["ink2"], 0, attrs=' class="p" style="animation-delay:1s"')
    return sheet.render()


def entete(theme, faces, left, right):
    sheet = Sheet(theme, 100, phrase(left))
    titre(sheet, faces, phrase(left), 46, X0 - 2, 76, sheet.c["ink"], attrs=' class="p"')
    sheet.text(faces["mono"], right.lower(), 16, X1, 72, sheet.c["ink2"], 0, "end", ' class="p"')
    return sheet.render()


def ligne(theme, faces, projet, order, lang, wide):
    """Une ligne de projet. Étroite (700) quand une capture se place à sa droite, pleine largeur sinon."""
    c = THEMES[theme]
    name, tech, year, descs = projet
    desc = descs[lang]
    width = W if wide else 700
    right = X1 if wide else 664
    lines = faces["texte"].wrap(desc, 21, 560)
    sheet = Sheet(theme, 260 if not wide else 214, f"{name} — {desc}", width=width)
    delay = 0.1 + order * 0.06
    sheet.rule(14, 0 if wide else X0, W if wide else 700, delay)
    sheet.body.append(f'<g class="r" style="animation-delay:{delay + 0.2:.2f}s">')
    sheet.text(faces["mono"], f"{tech.lower()} — {year}", 15, X0, 52, c["ink2"])
    ax, ay = right - 30, 30
    sheet.body.append(
        f'<circle cx="{ax + 14}" cy="{ay + 14}" r="15" fill="{c["accent"]}" stroke="{c["bord"]}" stroke-width="1"/>'
        f'<path fill="none" stroke="#1D1D1F" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" '
        f'd="M{ax + 9} {ay + 19}L{ax + 19} {ay + 9}M{ax + 11} {ay + 9}H{ax + 19}V{ay + 17}"/>'
    )
    size = 46
    while faces["titre"].width(name, size, SERRE * size) > right - X0 - 50:
        size -= 1
    titre(sheet, faces, name, size, X0 - 2, 122, c["ink"])
    for n, line in enumerate(lines):
        sheet.text(faces["texte"], line, 21, X0, 166 + n * 30, c["ink2"], -0.1)
    sheet.body.append("</g>")
    return sheet.render()


def pied(theme, faces, lang):
    c, tools = THEMES[theme], TEXTES[lang]["outils"]
    sheet = Sheet(theme, 236, ", ".join(tools))
    sheet.rule(14, 0, W)
    line = " — ".join(tools) + " — "
    size = 76
    span = faces["titre"].width(line, size, SERRE * size)
    sheet.extra_defs.append(f'<clipPath id="fenetre"><rect x="0" y="30" width="{W}" height="130"/></clipPath>')
    sheet.body.append('<g clip-path="url(#fenetre)"><g class="m">')
    titre(sheet, faces, line + line, size, X0, 122, c["ink"])
    sheet.body.append("</g></g>")
    sheet.css.append(
        f".m{{animation:defiler 46s linear infinite}}@keyframes defiler{{to{{transform:translateX(-{span:.0f}px)}}}}"
        "@media (prefers-reduced-motion:reduce){.m{animation:none}}"
    )
    sheet.rule(174, 0, W)
    sheet.body.append(f'<circle cx="{X0 + 6}" cy="203" r="6" fill="{c["accent"]}" stroke="{c["bord"]}" stroke-width="1"/>')
    titre(sheet, faces, "sica", 20, X0 + 22, 210, c["ink"])
    sheet.text(faces["mono"], "2026", 16, X1, 209, c["ink2"], 0, "end")
    return sheet.render()


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def write_readme(path, lang, names, captures):
    t = TEXTES[lang]

    def picture(light, dark, alt, width="100%"):
        return (
            f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{dark}">'
            f'<img src="assets/{light}" width="{width}" alt="{html.escape(alt)}"></picture>'
        )

    def piece(key, alt, width="100%"):
        return picture(names[key, lang, "clair"], names[key, lang, "sombre"], alt, width)

    steps = " → ".join(name.lower() for name, _ in t["etapes"])
    parts = [
        f'<a href="{t["autre"][1]}">{piece("langue", t["autre"][0].capitalize())}</a>',
        piece("ouverture", t["alt"]),
        piece("parcours", t["texte"][1]),
        piece("usine", f"{t['texte'][2]} : {steps}"),
        piece("projets", t["texte"][3]),
    ]
    for name, _, _, descs in PROJETS:
        key, alt = "ligne-" + slug(name), f"{name} — {descs[lang]}"
        if slug(name) in captures:
            shot = captures[slug(name)]
            row = piece(key, alt, "58.33%") + picture(shot["clair"], shot["sombre"], f"{name} : {t['capture']}", "41.66%")
        else:
            row = piece(key, alt)
        parts.append(f'<a href="{REPO}/{name}">{row}</a>')
    parts.append(piece("pied", ", ".join(t["outils"])))

    text = [f"<details>\n<summary>{t['texte'][0]}</summary>", "", f"**{t['texte'][1]}**", ""]
    text += [f"- **{period}** {x[lang][0]}. {x[lang][1]}" for period, _, x in PARCOURS]
    text += ["", f"**{t['texte'][2]}**", "", f"- {steps}. {t['regle'].capitalize()}.", "", f"**{t['texte'][3]}**", ""]
    text += [f"- [{name}]({REPO}/{name}) — {descs[lang]}" for name, _, _, descs in PROJETS]
    text += ["", "</details>"]
    parts.append("\n".join(text))
    path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")


def main():
    sans, mono = sys.argv[1], sys.argv[2]

    def instance(path, **axes):
        return instancer.instantiateVariableFont(TTFont(path), axes)

    faces = {
        "titre": Face("b", instance(sans, wght=500, wdth=100)),
        "texte": Face("c", instance(sans, wght=400, wdth=100)),
        "mono": Face("m", instance(mono, wght=400)),
    }
    root = Path(__file__).resolve().parent.parent
    out = root / "assets"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.svg"):
        old.unlink()
    # Captures préparées par outils/captures.py : capture-<projet>-<thème>-<empreinte>.webp
    captures = {}
    for shot in out.glob("capture-*.webp"):
        project, theme, _ = shot.stem[len("capture-") :].rsplit("-", 2)
        captures.setdefault(project, {})[theme] = shot.name
    names = {}
    for lang, t in TEXTES.items():
        for theme in THEMES:
            files = {
                "langue": langue(theme, faces, lang),
                "ouverture": ouverture(theme, faces, lang),
                "parcours": parcours(theme, faces, lang),
                "usine": usine(theme, faces, lang),
                "projets": entete(theme, faces, t["projets"][0], f"{len(PROJETS)} {t['projets'][1]}"),
                "pied": pied(theme, faces, lang),
            }
            for i, projet in enumerate(PROJETS):
                key = slug(projet[0])
                files[f"ligne-{key}"] = ligne(theme, faces, projet, i, lang, wide=key not in captures)
            for key, content in files.items():
                mark = hashlib.sha256(content.encode()).hexdigest()[:6]
                names[key, lang, theme] = f"{key}-{lang}-{theme}-{mark}.svg"
                (out / names[key, lang, theme]).write_text(content, encoding="utf-8")
    write_readme(root / "README.md", "fr", names, captures)
    write_readme(root / "README.en.md", "en", names, captures)
    total = sum(f.stat().st_size for f in out.iterdir())
    print(f"{len(list(out.iterdir()))} fichiers, {total // 1024} Ko")


if __name__ == "__main__":
    main()
