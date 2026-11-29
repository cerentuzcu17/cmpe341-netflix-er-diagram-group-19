# Generates SVG artwork for cards, backdrops and episodes.

import random
import textwrap
from urllib.parse import quote
from xml.sax.saxutils import escape

WIDTH, HEIGHT = 640, 360

# Genre priority
GENRE_ORDER = ["Reality TV", "Fashion & Lifestyle", "Thriller", "Mystery", "Historical", "Romance",
               "Sci-Fi & Fantasy", "Teen", "Comedy", "Drama"]

# Colors: background, middle, highlight
PALETTES = {
    "Drama": [("#120d0b", "#5c3324", "#e3a86b"), ("#0b0f14", "#2f4a5e", "#d7e3ec")],
    "Romance": [("#1f0914", "#9c2f4c", "#f7b6c4"), ("#1a0b07", "#b0522f", "#ffd2a6")],
    "Comedy": [("#102038", "#e0832f", "#ffe08a"), ("#0c2a24", "#21a179", "#fff07a")],
    "Reality TV": [("#26082f", "#d8436f", "#ffc65c"), ("#06233a", "#1f8fb3", "#ffe0a3")],
    "Sci-Fi & Fantasy": [("#040919", "#1d4a86", "#86d6ff"), ("#0d0619", "#4b2a86", "#f0b8ff")],
    "Thriller": [("#04080a", "#183a40", "#9fe3d6"), ("#0a0505", "#4a1616", "#ff9c8a")],
    "Historical": [("#170f08", "#77552b", "#ecd29c"), ("#0e1012", "#4d5a52", "#e6dcc3")],
    "Teen": [("#0f0722", "#6a2ad6", "#ff7bd8"), ("#04131f", "#0f7fb3", "#7cf3ff")],
    "Fashion & Lifestyle": [("#0b0b0b", "#b8912a", "#f5e6c1"), ("#140707", "#9e1b32", "#ffd9de")],
    "Mystery": [("#080a13", "#3a2c5e", "#c9b6ea"), ("#06100d", "#24493c", "#c8f0d8")],
}
SERIF_GENRES = {"Drama", "Romance", "Historical", "Mystery"}


def main_genre(genres: list[str]) -> str:
    for genre in GENRE_ORDER:
        if genre in genres:
            return genre
    return "Drama"


# Artwork shapes

def _orbits(rng, dark, mid, light):
    stars = "".join(
        f'<circle cx="{rng.uniform(0, WIDTH):.0f}" cy="{rng.uniform(0, HEIGHT):.0f}" r="{rng.uniform(0.4, 1.6):.1f}" '
        f'fill="#fff" opacity="{rng.uniform(0.3, 0.9):.2f}"/>' for _ in range(90))
    cx, cy, r = rng.uniform(380, 560), rng.uniform(60, 220), rng.uniform(90, 150)
    return (stars
            + f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.0f}" fill="url(#planet)"/>'
            + f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{r * 1.9:.0f}" ry="{r * 0.35:.0f}" fill="none" '
              f'stroke="{light}" stroke-opacity="0.45" stroke-width="2" transform="rotate(-14 {cx:.0f} {cy:.0f})"/>')


def _light_slit(rng, dark, mid, light):
    x = rng.uniform(260, 520)
    fog = "".join(
        f'<ellipse cx="{rng.uniform(0, WIDTH):.0f}" cy="{rng.uniform(220, 360):.0f}" rx="{rng.uniform(120, 260):.0f}" '
        f'ry="{rng.uniform(20, 50):.0f}" fill="{mid}" opacity="0.5" filter="url(#soft)"/>' for _ in range(5))
    trees = "".join(
        f'<rect x="{i * 22 + rng.uniform(-6, 6):.0f}" y="{rng.uniform(150, 250):.0f}" width="{rng.uniform(3, 8):.0f}" '
        f'height="220" fill="{dark}"/>' for i in range(30))
    return (f'<polygon points="{x - 18:.0f},0 {x + 18:.0f},0 {x + 140:.0f},{HEIGHT} {x - 140:.0f},{HEIGHT}" '
            f'fill="{light}" opacity="0.22" filter="url(#soft)"/>' + fog + trees)


def _bokeh(rng, dark, mid, light):
    return "".join(
        f'<circle cx="{rng.uniform(0, WIDTH):.0f}" cy="{rng.uniform(0, HEIGHT):.0f}" r="{rng.uniform(12, 70):.0f}" '
        f'fill="{rng.choice([mid, light, "#fff"])}" opacity="{rng.uniform(0.08, 0.4):.2f}" filter="url(#soft)"/>'
        for _ in range(26))


def _sunset(rng, dark, mid, light):
    cx, cy = rng.uniform(220, 460), rng.uniform(170, 230)
    stripes = "".join(f'<rect x="0" y="{cy + i * 16 - 40:.0f}" width="{WIDTH}" height="{3 + i * 1.6:.0f}" fill="{dark}"/>'
                      for i in range(8))
    return (f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="130" fill="url(#sun)"/>' + stripes
            + f'<rect x="0" y="{cy + 92:.0f}" width="{WIDTH}" height="{HEIGHT}" fill="{dark}" opacity="0.85"/>')


def _arches(rng, dark, mid, light):
    width = rng.choice([90, 110, 130])
    glow_x = rng.uniform(150, 490)
    arches = "".join(
        f'<path d="M{x} {HEIGHT} V170 a{width / 2 - 12} {width / 2 - 12} 0 0 1 {width - 24} 0 V{HEIGHT} Z" '
        f'fill="{light}" opacity="0.14"/>' for x in range(-20, WIDTH, width))
    pillars = "".join(f'<rect x="{x - 10}" y="110" width="20" height="{HEIGHT}" fill="{dark}" opacity="0.9"/>'
                      for x in range(-20, WIDTH + width, width))
    return (f'<circle cx="{glow_x:.0f}" cy="200" r="170" fill="{light}" opacity="0.35" filter="url(#soft)"/>'
            + arches + pillars
            + f'<rect x="0" y="96" width="{WIDTH}" height="16" fill="{dark}" opacity="0.9"/>'
            + f'<rect x="0" y="310" width="{WIDTH}" height="50" fill="{dark}" opacity="0.85"/>')


def _color_blocks(rng, dark, mid, light):
    angle = rng.uniform(-30, -15)
    blocks = "".join(
        f'<rect x="{rng.uniform(-100, 600):.0f}" y="-200" width="{rng.uniform(40, 160):.0f}" height="800" '
        f'fill="{rng.choice([mid, light, dark])}" opacity="{rng.uniform(0.35, 0.9):.2f}" '
        f'transform="rotate({angle:.0f} 320 180)"/>' for _ in range(6))
    lines = "".join(f'<line x1="0" y1="{y}" x2="{WIDTH}" y2="{y - 120}" stroke="{light}" stroke-opacity="0.5"/>'
                    for y in range(140, 520, 70))
    return blocks + lines


def _confetti(rng, dark, mid, light):
    colours = [mid, light, "#ffffff", "#ff5d73", "#4fd1c5"]
    pieces = []
    for _ in range(70):
        x, y = rng.uniform(0, WIDTH), rng.uniform(0, HEIGHT)
        pieces.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{rng.uniform(6, 16):.0f}" height="{rng.uniform(3, 7):.0f}" '
                      f'fill="{rng.choice(colours)}" opacity="{rng.uniform(0.5, 0.95):.2f}" '
                      f'transform="rotate({rng.uniform(0, 180):.0f} {x:.0f} {y:.0f})"/>')
    return "".join(pieces)


def _neon_grid(rng, dark, mid, light):
    horizon = rng.uniform(170, 210)
    lines = "".join(f'<line x1="{320 + (x - 320) * 0.15:.0f}" y1="{horizon:.0f}" x2="{x}" y2="{HEIGHT}" '
                    f'stroke="{light}" stroke-opacity="0.55"/>' for x in range(-400, 1100, 70))
    rows = "".join(f'<line x1="0" y1="{horizon + d:.0f}" x2="{WIDTH}" y2="{horizon + d:.0f}" stroke="{light}" '
                   f'stroke-opacity="0.45"/>' for d in (6, 16, 30, 50, 78, 115, 165))
    return (f'<rect x="0" y="{horizon:.0f}" width="{WIDTH}" height="{HEIGHT}" fill="{dark}"/>' + lines + rows
            + f'<circle cx="320" cy="{horizon:.0f}" r="70" fill="{light}" opacity="0.5" filter="url(#soft)"/>')


def _spotlight(rng, dark, mid, light):
    x = rng.uniform(300, 520)
    dust = "".join(f'<circle cx="{x + rng.uniform(-120, 120):.0f}" cy="{rng.uniform(40, 320):.0f}" '
                   f'r="{rng.uniform(0.6, 1.8):.1f}" fill="{light}" opacity="{rng.uniform(0.3, 0.8):.2f}"/>'
                   for _ in range(40))
    return (f'<polygon points="{x - 10:.0f},0 {x + 10:.0f},0 {x + 170:.0f},{HEIGHT} {x - 170:.0f},{HEIGHT}" '
            f'fill="url(#beam)" filter="url(#soft)"/>' + dust +
            f'<ellipse cx="{x:.0f}" cy="{HEIGHT - 20}" rx="190" ry="26" fill="{light}" opacity="0.25" filter="url(#soft)"/>'
            f'<rect x="0" y="{HEIGHT - 30}" width="{WIDTH}" height="30" fill="{dark}" opacity="0.6"/>')


def _skyline(rng, dark, mid, light):
    parts = [f'<circle cx="{rng.uniform(80, 560):.0f}" cy="{rng.uniform(60, 140):.0f}" r="{rng.uniform(60, 110):.0f}" '
             f'fill="{light}" opacity="0.35" filter="url(#soft)"/>']
    x = -10
    while x < WIDTH:
        width, height = rng.uniform(30, 70), rng.uniform(80, 230)
        top = HEIGHT - height
        parts.append(f'<rect x="{x:.0f}" y="{top:.0f}" width="{width:.0f}" height="{height:.0f}" fill="{dark}"/>')
        for wy in range(int(top) + 10, HEIGHT - 10, 14):
            for wx in range(int(x) + 6, int(x + width) - 6, 10):
                if rng.random() < 0.28:
                    parts.append(f'<rect x="{wx}" y="{wy}" width="4" height="6" fill="{light}" '
                                 f'opacity="{rng.uniform(0.4, 0.9):.2f}"/>')
        x += width + rng.uniform(2, 8)
    return "".join(parts)


def _stage_lights(rng, dark, mid, light):
    beams = []
    for i in range(5):
        x = 40 + i * 140 + rng.uniform(-30, 30)
        tilt = rng.uniform(-90, 90)
        colour = rng.choice([light, mid, "#ffffff"])
        beams.append(f'<polygon points="{x - 8:.0f},0 {x + 8:.0f},0 {x + tilt + 70:.0f},{HEIGHT - 60} '
                     f'{x + tilt - 70:.0f},{HEIGHT - 60}" fill="{colour}" opacity="0.28" filter="url(#soft)"/>')
    return ("".join(beams)
            + f'<ellipse cx="320" cy="{HEIGHT - 40}" rx="360" ry="60" fill="{light}" opacity="0.3" filter="url(#soft)"/>'
            + f'<rect x="0" y="{HEIGHT - 40}" width="{WIDTH}" height="40" fill="{dark}" opacity="0.7"/>')


# Artwork by genre
MOTIFS = {
    "Sci-Fi & Fantasy": [_orbits], "Thriller": [_light_slit, _skyline], "Mystery": [_light_slit],
    "Romance": [_bokeh, _skyline], "Reality TV": [_sunset, _stage_lights], "Historical": [_arches],
    "Fashion & Lifestyle": [_color_blocks], "Comedy": [_confetti], "Teen": [_neon_grid],
    "Drama": [_spotlight, _skyline],
}


# Title text

def _title_text(name: str, genre: str) -> str:
    if genre in SERIF_GENRES:
        lines = textwrap.wrap(name, 16)[:3]
        font = 'font-family="Georgia, \'Times New Roman\', serif" font-weight="700"'
    else:
        lines = textwrap.wrap(name.upper(), 14)[:3]
        font = 'font-family="\'Helvetica Neue\', Helvetica, Arial, sans-serif" font-weight="900"'
    size = {1: 48, 2: 44}.get(len(lines), 36)
    top = HEIGHT - 34 - (len(lines) - 1) * size
    spans = "".join(f'<tspan x="34" y="{top + i * size}">{escape(line)}</tspan>' for i, line in enumerate(lines))
    return f'<text {font} font-size="{size}" fill="#fff">{spans}</text>'


# Picture

def render(title_id: int, title_name: str, genres: list[str], style: str = "card", variant: int = 0) -> str:
    genre = main_genre(genres)
    dark, mid, light = PALETTES[genre][title_id % len(PALETTES[genre])]
    rng = random.Random(title_id * 7919 + variant * 104729)
    angle = rng.uniform(0, 360)
    motifs = MOTIFS[genre]
    motif = motifs[(title_id // 2) % len(motifs)](rng, dark, mid, light)
    text = _title_text(title_name, genre) if style == "card" else ""
    shade = '<rect width="100%" height="100%" fill="url(#bottom)"/>' if style == "card" else ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}">
<defs>
<linearGradient id="bg" gradientTransform="rotate({angle:.0f} .5 .5)"><stop offset="0" stop-color="{dark}"/><stop offset="1" stop-color="{mid}"/></linearGradient>
<radialGradient id="planet" cx=".35" cy=".35"><stop offset="0" stop-color="{light}"/><stop offset=".6" stop-color="{mid}"/><stop offset="1" stop-color="{dark}"/></radialGradient>
<radialGradient id="sun"><stop offset="0" stop-color="{light}"/><stop offset="1" stop-color="{mid}"/></radialGradient>
<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{light}" stop-opacity=".7"/><stop offset="1" stop-color="{light}" stop-opacity="0"/></linearGradient>
<radialGradient id="vignette" r=".75"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".75"/></radialGradient>
<linearGradient id="bottom" x1="0" y1="0" x2="0" y2="1"><stop offset=".45" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".7"/></linearGradient>
<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14"/></filter>
</defs>
<rect width="100%" height="100%" fill="url(#bg)"/>
{motif}
<rect width="100%" height="100%" fill="url(#vignette)"/>
{shade}{text}
</svg>"""


def fallback() -> str:
    # Neutral artwork for unavailable titles.
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}">'
            f'<rect width="100%" height="100%" fill="#222"/></svg>')


def mosaic(titles: list[dict]) -> str:
    # Embed separate SVGs so gradient and filter IDs do not clash.
    columns, rows, card_width, card_height, gap = 8, 6, 320, 180, 10
    width = columns * (card_width + gap)
    height = rows * (card_height + gap)
    cards = []
    card_count = columns * rows if titles else 0
    for i in range(card_count):
        title = titles[i % len(titles)]
        card = quote(render(title["title_id"], title["title_name"], title["genres"]), safe=" ,.:;=/'()+-")
        x, y = (i % columns) * (card_width + gap), (i // columns) * (card_height + gap)
        cards.append(f'<image x="{x}" y="{y}" width="{card_width}" height="{card_height}" '
                     f'href="data:image/svg+xml,{card}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">'
            f'<rect width="100%" height="100%" fill="#000"/>{"".join(cards)}</svg>')
