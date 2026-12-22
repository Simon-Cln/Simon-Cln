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
        "AH_CTT",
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
        "SWIFTUI / REACT / FASTAPI",
        "2026",
        {
            "fr": "Veille technique en IA, sur iPhone et sur le web : briefs générés, score de pertinence par sujet.",
            "en": "AI technical watch, on iPhone and on the web: generated briefs, relevance score per topic.",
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
        "AssemblySimulator",
        "JAVA",
        "2023",
        {
            "fr": "Simulateur d’assembleur : unité arithmétique, mémoire, pile et exécution de programmes.",
            "en": "Assembly simulator: arithmetic unit, memory, stack and program execution.",
        },
    ),
    (
        "Smith_Waterman_Algorithm",
        "JAVA",
        "2023",
        {
            "fr": "Alignement local de séquences d’ADN par l’algorithme de Smith-Waterman.",
            "en": "Local DNA sequence alignment with the Smith-Waterman algorithm.",
        },
    ),
    (
        "Semaphore_Process",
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
    """L'usine agentique en une phrase composée : pas de schéma, seulement la chaîne et sa règle."""
    c, t = THEMES[theme], TEXTES[lang]
    steps = [name.lower() for name, _ in t["etapes"]]
    size, gap, arrow = 64, 26, 44
    sheet = Sheet(theme, 318, f"{t['usine'][0].capitalize()} : " + " → ".join(steps) + f". {t['regle'].capitalize()}.")
    sheet.text(faces["mono"], t["usine"][0], 14, X0, 42, c["ink"], 2.2, attrs=' class="p"')
    sheet.text(faces["mono"], t["usine"][1], 14, X1, 42, c["ink2"], 2.2, "end", ' class="p"')
    sheet.rule(62)
    x, y, row = X0, 150, 0
    for i, word in enumerate(steps):
        width = faces["fin"].width(word, size, 0.5)
        if i and x + arrow + gap + width > X1:
            x, y, row = X0, y + 84, row + 1
        sheet.body.append(f'<g class="r" style="animation-delay:{0.2 + i * 0.14:.2f}s">')
        if i:
            ay = y - 21
            sheet.body.append(
                f'<path fill="none" stroke="{c["ink2"]}" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" '
                f'd="M{x:.0f} {ay}H{x + arrow:.0f}M{x + arrow - 9:.0f} {ay - 8}L{x + arrow:.0f} {ay}L{x + arrow - 9:.0f} {ay + 8}"/>'
            )
            x += arrow + gap
        if i == 3:  # la revue humaine, seule étape en couleur
            sheet.body.append(
                f'<rect x="{x - 10:.0f}" y="{y - 58}" width="{width + 20:.0f}" height="76" fill="{c["accent"]}" stroke="{c["bord"]}" stroke-width="1"/>'
            )
        sheet.text(faces["fin"], word, size, x, y, c["sur"] if i == 3 else c["ink"], 0.5)
        sheet.body.append("</g>")
        x += width + gap
    sheet.rule(y + 48, delay=0.6)
    sheet.text(faces["mono"], t["regle"], 13, X0, y + 80, c["ink2"], 1.8, attrs=' class="p" style="animation-delay:1s"')
    sheet.height = y + 104
    return sheet.render()


def entete(theme, faces, left, right):
    c = THEMES[theme]
    sheet = Sheet(theme, 84, left.capitalize())
    sheet.text(faces["mono"], left, 14, X0, 52, c["ink"], 2.2, attrs=' class="p"')
    sheet.text(faces["mono"], right, 14, X1, 52, c["ink2"], 2.2, "end", ' class="p"')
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
    sheet.rule(14, X0, right if wide else 700, delay)
    sheet.body.append(f'<g class="r" style="animation-delay:{delay + 0.2:.2f}s">')
    sheet.text(faces["mono"], f"{tech}  —  {year}", 13, X0, 50, c["ink2"], 1.6)
    ax, ay = right - 30, 30
    sheet.body.append(
        f'<circle cx="{ax + 14}" cy="{ay + 14}" r="15" fill="{c["accent"]}" stroke="{c["bord"]}" stroke-width="1"/>'
        f'<path fill="none" stroke="#17191B" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" '
        f'd="M{ax + 9} {ay + 19}L{ax + 19} {ay + 9}M{ax + 11} {ay + 9}H{ax + 19}V{ay + 17}"/>'
    )
    size = 50
    while faces["fin"].width(name, size, 0.4) > right - X0 - 50:
        size -= 1
    sheet.text(faces["fin"], name, size, X0 - 2, 124, c["ink"], 0.4)
    for n, line in enumerate(lines):
        sheet.text(faces["texte"], line, 21, X0, 168 + n * 30, c["ink2"], 0.15)
    sheet.body.append("</g>")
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
