"""Draw the README banner (docs/banner.svg). Letters are converted to outlines, so no font is needed to view it.
Run on a Mac: .venv/bin/python scripts/readme_art.py"""
from pathlib import Path
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONT = TTFont("/System/Library/Fonts/Supplemental/NotoSansSiddham-Regular.otf")
GLYPHS, CMAP = FONT.getGlyphSet(), FONT.getBestCmap()


def letter(cp, cx, cy, size, color):
    """One Siddham letter as a path, centred on (cx, cy), fitting a size x size square."""
    name = CMAP[cp]
    box, pen = BoundsPen(GLYPHS), SVGPathPen(GLYPHS)
    GLYPHS[name].draw(box)
    GLYPHS[name].draw(pen)
    x0, y0, x1, y1 = box.bounds
    s = size / max(x1 - x0, y1 - y0)
    return (f'<path fill="{color}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.4f},{-s:.4f}) '
            f'translate({-(x0 + x1) / 2:.1f},{-(y0 + y1) / 2:.1f})" d="{pen.getCommands()}"/>')


STONE, EDGE = "#C9C2B4", "#8F877A"
tiers = [  # shape, letter, letter centre y, letter size, name, element
    (f'<path d="M170 22 C186 40 200 50 200 66 C200 82 187 90 170 90 C153 90 140 82 140 66 C140 50 154 40 170 22 Z"/>', 0x1158F, 66, 32, "KHA", "space"),
    ('<path d="M112 100 H228 C226 132 202 150 170 150 C138 150 114 132 112 100 Z"/>', 0x115AE, 122, 40, "HA", "wind"),
    ('<path d="M170 156 C192 180 222 196 258 208 V214 H82 V208 C118 196 148 180 170 156 Z"/>', 0x115A8, 192, 36, "RA", "fire"),
    ('<ellipse cx="170" cy="266" rx="62" ry="49"/>', 0x115AA, 266, 46, "VA", "water"),
    ('<rect x="100" y="319" width="140" height="84" rx="3"/>', 0x11580, 361, 50, "A", "earth"),
]
parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 430" width="1200" height="430" role="img" '
         'aria-label="A gorinto with its five seed syllables, beside the title Reading Bonji on Stone">',
         '<rect width="1200" height="430" rx="18" fill="#1B2327"/>']
for shape, cp, y, size, name, element in tiers:
    parts.append(f'<g fill="{STONE}" stroke="{EDGE}" stroke-width="2">{shape}</g>')
    parts.append(letter(cp, 170, y, size, "#1B2327"))
    parts.append(f'<line x1="272" y1="{y}" x2="292" y2="{y}" stroke="#E0823D" stroke-width="2"/>'
                 f'<text x="302" y="{y + 6}" font-family="Helvetica, Arial, sans-serif" font-size="17" fill="#C9C2B4">'
                 f'<tspan font-weight="bold" fill="#F2EDE3">{name}</tspan> {element}</text>')
parts.append('<g font-family="Georgia, \'Times New Roman\', serif" fill="#F2EDE3">'
             '<text x="470" y="170" font-size="60">Reading Bonji</text>'
             '<text x="470" y="238" font-size="60">on Stone</text></g>'
             '<rect x="472" y="266" width="90" height="4" fill="#E0823D"/>'
             '<g font-family="Helvetica, Arial, sans-serif" font-size="23" fill="#C9C2B4">'
             '<text x="470" y="312">Which of the five letters is it?</text>'
             '<text x="470" y="346">Four image readers, then an A* search over the order of the tiers.</text></g>')
parts.append("</svg>")
(ROOT / "docs/banner.svg").write_text("\n".join(parts))
print("wrote docs/banner.svg")
