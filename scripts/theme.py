"""Shared palette, font embedding and window chrome for the profile SVGs.

Palette: Dubai at night. Deep indigo sky, warm sand, the cyan of the skyline.
"""
import base64
from pathlib import Path
from xml.sax.saxutils import escape

FONT_DIR = Path(__file__).resolve().parent / "fonts"

NIGHT = "#0F1528"      # window background
NIGHT_HI = "#161E38"   # title bar
RULE = "#2A3456"       # borders, dividers
SAND = "#E8C995"       # portrait, values
DUNE = "#B98A55"       # muted sand, secondary values
NEON = "#7DE3EC"       # keys, highlights, the shimmer
DUSK = "#8C93B5"       # labels, prompts, captions
ROSE = "#E59CAB"       # one warm accent (the @ and the cursor)
GLINT = "#F4EEE3"      # the white pixels on the lenses


def font_css() -> str:
    """@font-face rules with JetBrains Mono (OFL) embedded as base64 WOFF2.

    GitHub serves README images through a proxy that blocks external fonts,
    so the font must live inside the SVG for the monospace grid to line up.
    """
    rules = []
    for weight, name in ((400, "Regular"), (700, "Bold")):
        data = (FONT_DIR / f"JetBrainsMono-{name}-subset.woff2").read_bytes()
        b64 = base64.b64encode(data).decode()
        rules.append(
            "@font-face{font-family:'JBM';font-weight:%d;"
            "src:url(data:font/woff2;base64,%s) format('woff2');}" % (weight, b64)
        )
    return "".join(rules)


def window(width: int, height: int, title: str, body: str, css: str = "", defs: str = "",
           label: str = "") -> str:
    """Wrap SVG body markup in a terminal window."""
    dots = "".join(
        f'<circle cx="{22 + i * 18}" cy="17" r="5.5" fill="{c}"/>'
        for i, c in enumerate((ROSE, SAND, NEON))
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(label or title)}">
<title>{escape(label or title)}</title>
<defs>
<style>{font_css()}
text{{font-family:'JBM',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre;}}
{css}
</style>
<pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#ffffff" opacity="0.025"/></pattern>
<clipPath id="win"><rect width="{width}" height="{height}" rx="12"/></clipPath>
{defs}
</defs>
<g clip-path="url(#win)">
<rect width="{width}" height="{height}" fill="{NIGHT}"/>
<rect width="{width}" height="34" fill="{NIGHT_HI}"/>
<line x1="0" y1="34" x2="{width}" y2="34" stroke="{RULE}"/>
{dots}
<text x="{width / 2}" y="22" text-anchor="middle" font-size="12.5" fill="{DUSK}">{escape(title)}</text>
{body}
<rect y="34" width="{width}" height="{height - 34}" fill="url(#scan)"/>
</g>
<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="none" stroke="{RULE}"/>
</svg>
"""
