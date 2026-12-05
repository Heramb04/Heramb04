"""Build assets/hero.svg: 3D ASCII thug-life glasses, swaying in a
three-quarter view, beside a
neofetch-style card, with an equalizer bouncing underneath.

Usage:
    python scripts/build_hero.py

Edit INFO below to change the card. Needs numpy.
"""
import math
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np

import glasses3d
from theme import DUNE, DUSK, GLINT, NEON, RULE, ROSE, SAND, window

ROOT = Path(__file__).resolve().parent.parent

# The neofetch card. Keep values under ~44 characters so they fit.
USER, HOST = "heramb", "gg"

# Jobs, with start and end dates. The experience badges are worked out from
# these every time the card is built (the daily workflow rebuilds it), so the
# months stay right without anyone editing them. end=None means current.
NOW_JOB = ("SDE @ Invade Agro Global, Dubai", date(2026, 9, 24), None)
LAST_JOB = ("AI SDE Intern @ Invade Code Ltd", date(2026, 1, 1), date(2026, 8, 31))
HON_MENTIONS = "None (yet)"


def months(start: date, end: date | None) -> float:
    return ((end or date.today()) - start).days / 30.44


def span(m: float) -> str:
    # Count the month you are in, the way people say "I'm 3 months in".
    m = max(1, math.ceil(m - 1e-9))
    years, rest = divmod(m, 12)
    if not years:
        return f"{rest} mo"
    return f"{years} yr" + (f" {rest} mo" if rest else "")


# (key, value, badge or None). A badge is drawn as a small pill after the value.
INFO = [
    ("Name", "Heramb Joshi", None),
    ("Role", "AI-native software engineer", None),
    ("Does", NOW_JOB[0], span(months(*NOW_JOB[1:]))),
    ("Last job", LAST_JOB[0], span(months(*LAST_JOB[1:]))),
    ("Experience", "total", span(months(*NOW_JOB[1:]) + months(*LAST_JOB[1:]))),
    ("Hon. mentions", HON_MENTIONS, None),
    ("Cloud", "AWS, Azure, GCP, Kubernetes, Docker", None),
    ("DevOps", "Terraform, GitHub Actions, ArgoCD, Grafana", None),
    ("AI", "LLM serving (vLLM), RAG, MCP, agents", None),
    ("Building", "Korve, a visual builder for AWS (beta)", None),
    ("Education", "Pursuing master's in CS (MCA)", None),
    ("", "B.Sc. Cloud Computing (Hons.)", None),
]

W, H = 1000, 540
PANEL_X0, PANEL_X1 = 26, 428          # left panel, the glasses live here
CARD_X, CARD_Y, CARD_FS, CARD_LH = 462, 78, 14, 25
LH_EM = 1.05                          # ASCII line height in em
# Pose: three-quarter view facing right (arms trailing off to the left), with a
# slow sway around it so the 3D shape reads.
POSE, SWAY = -0.62, 0.13              # radians
FRAMES, SPIN_SECONDS = 32, 4.0        # one sway cycle


def glasses_frames() -> tuple[list[list[str]], list[np.ndarray]]:
    cell_aspect = 0.6 / LH_EM
    frames, glints = [], []
    for k in range(FRAMES):
        a = POSE + SWAY * np.sin(2 * np.pi * k / FRAMES)
        lines, glint = glasses3d.render(80, 44, a, cell_aspect)
        frames.append(lines)
        glints.append(glint)
    # Crop every frame to the same box so the glasses spin in place.
    rows = [i for f in frames for i, l in enumerate(f) if l.strip()]
    cols = [j for f in frames for l in f for j, c in enumerate(l) if c != " "]
    r0, r1, c0, c1 = min(rows), max(rows) + 1, min(cols), max(cols) + 1
    return ([[l[c0:c1] for l in f[r0:r1]] for f in frames],
            [g[r0:r1, c0:c1] for g in glints])


def colored_row(text: str, glint) -> str:
    """Split a row into runs styled as glint (white), lit frame (sand) or shadow (dune)."""
    def tone(k: int, ch: str) -> str:
        if ch == " ":
            return ""
        if glint[k]:
            return "h"   # the lens glints
        i = glasses3d.RAMP.index(ch)
        return "d" if i <= 8 else "s"

    out, run, run_tone = [], "", None
    for k, ch in enumerate(text):
        t = tone(k, ch) or run_tone  # spaces join the current run
        if run and t != run_tone:
            out.append((run, run_tone))
            run = ""
        run += ch
        run_tone = t
    if run:
        out.append((run, run_tone))
    return "".join(
        f'<tspan class="{t}">{escape(r)}</tspan>' if t else escape(r) for r, t in out
    )


def build() -> str:
    frames, glints = glasses_frames()
    n_rows, n_cols = len(frames[0]), max(len(l) for f in frames for l in f)
    panel_w = PANEL_X1 - PANEL_X0
    char_w = panel_w / n_cols
    fs = char_w / 0.6
    lh = fs * LH_EM
    art_h = n_rows * lh
    eq_top = H - 80
    art_y0 = 46 + (eq_top - 46 - art_h) / 2   # centre between title bar and equalizer
    step = SPIN_SECONDS / FRAMES

    groups = []
    for k, frame in enumerate(frames):
        rows = []
        for i, line in enumerate(frame):
            if not line.strip():
                continue
            # The embedded font keeps the grid exact, so no textLength is needed.
            rows.append(f'<text x="{PANEL_X0}" y="{art_y0 + (i + 1) * lh:.1f}">{colored_row(line, glints[k][i])}</text>')
        groups.append(f'<g class="f" style="animation-delay:{k * step:.3f}s">{"".join(rows)}</g>')
    art = f'<g class="bob">{"".join(groups)}</g>'

    # Equalizer bars under the glasses.
    bars = []
    n_bars, bar_w, gap = 32, 7, 5.7
    total = n_bars * bar_w + (n_bars - 1) * gap
    bx0 = PANEL_X0 + (panel_w - total) / 2
    rng = np.random.default_rng(7)
    for b in range(n_bars):
        dur = rng.uniform(0.55, 1.25)
        delay = -rng.uniform(0, 1.2)
        h = 34 * (0.55 + 0.45 * np.sin(np.pi * (b + 0.5) / n_bars))  # taller in the middle
        bars.append(
            f'<rect class="eq" x="{bx0 + b * (bar_w + gap):.1f}" y="{eq_top + 40 - h:.1f}" '
            f'width="{bar_w}" height="{h:.1f}" rx="1.5" fill="url(#eqfill)" '
            f'style="animation-duration:{dur:.2f}s;animation-delay:{delay:.2f}s"/>'
        )

    # --- card ---------------------------------------------------------------
    t0 = 0.5
    cmd = "neofetch"
    type_dur = 0.08 * len(cmd)
    t_out = t0 + type_dur + 0.25
    line_gap = 0.07

    def line(n: float, inner: str, delay: float) -> str:
        y = CARD_Y + n * CARD_LH
        return (f'<text class="o" x="{CARD_X}" y="{y}" font-size="{CARD_FS}" '
                f'style="animation-delay:{delay:.2f}s">{inner}</text>')

    def ts(text: str, color: str, bold: bool = False) -> str:
        weight = ' font-weight="700"' if bold else ""
        return f'<tspan fill="{color}"{weight}>{escape(text)}</tspan>'

    card = []
    prompt = ts("~ ", DUSK) + ts("$ ", NEON)
    card.append(f'<text x="{CARD_X}" y="{CARD_Y}" font-size="{CARD_FS}">{prompt}</text>')
    cmd_x = CARD_X + 4 * CARD_FS * 0.6
    card.append(
        f'<text x="{cmd_x:.1f}" y="{CARD_Y}" font-size="{CARD_FS}" fill="{SAND}" class="type" '
        f'style="animation-delay:{t0:.2f}s;animation-duration:{type_dur:.2f}s;'
        f'animation-timing-function:steps({len(cmd)})">{cmd}</text>'
    )
    n = 1.0
    host = ts(USER, NEON, True) + ts("@", ROSE, True) + ts(HOST, SAND, True)
    card.append(line(n, host, t_out)); n += 1
    card.append(line(n, ts("─" * (len(USER) + 1 + len(HOST)), RULE), t_out + line_gap)); n += 1
    key_w = max(len(k) for k, _, _ in INFO) + 2
    cw = CARD_FS * 0.6
    for j, (k, v, badge) in enumerate(INFO):
        delay = t_out + (j + 2) * line_gap
        card.append(line(n, ts(k.ljust(key_w), NEON) + ts(v, SAND), delay))
        if badge:
            bx = CARD_X + (key_w + len(v) + 1.2) * cw
            by = CARD_Y + n * CARD_LH
            bw = (len(badge) + 1.6) * cw
            card.append(
                f'<g class="o" style="animation-delay:{delay:.2f}s">'
                f'<rect x="{bx:.1f}" y="{by - 13.5:.1f}" width="{bw:.1f}" height="18" rx="9" '
                f'fill="none" stroke="{ROSE}" stroke-opacity="0.7"/>'
                f'<text x="{bx + 0.8 * cw:.1f}" y="{by}" font-size="{CARD_FS - 1}" fill="{ROSE}">{escape(badge)}</text></g>'
            )
        n += 1
    n += 0.4
    swatch_delay = t_out + (len(INFO) + 2) * line_gap
    sw_y = CARD_Y + n * CARD_LH
    swatches = "".join(
        f'<rect x="{CARD_X + i * 30}" y="{sw_y - 13}" width="26" height="14" rx="2" fill="{c}"/>'
        for i, c in enumerate(("#0F1528", "#2A3456", DUSK, DUNE, SAND, NEON, ROSE, "#F4EEE3"))
    )
    card.append(f'<g class="o" style="animation-delay:{swatch_delay:.2f}s">{swatches}</g>')
    n += 1.4
    end_y = CARD_Y + n * CARD_LH
    end_delay = swatch_delay + 0.25
    card.append(f'<text x="{CARD_X}" y="{end_y}" font-size="{CARD_FS}" class="o" '
                f'style="animation-delay:{end_delay:.2f}s">{prompt}</text>')
    card.append(f'<rect class="cursor" x="{cmd_x:.1f}" y="{end_y - 13}" width="9" height="16" '
                f'fill="{ROSE}" style="animation-delay:{end_delay:.2f}s,{end_delay:.2f}s"/>')

    pct = 100 / FRAMES
    css = f"""
.f text{{font-size:{fs:.2f}px;}}
.h{{fill:{GLINT}}}.s{{fill:{SAND}}}.d{{fill:{DUNE}}}
.f{{visibility:hidden;animation:spin {SPIN_SECONDS}s step-end infinite;}}
.bob .f:first-child{{visibility:visible;}}
@keyframes spin{{0%{{visibility:visible}}{pct:.3f}%,100%{{visibility:hidden}}}}
.bob{{animation:bob 3.2s ease-in-out infinite;}}
@keyframes bob{{0%,100%{{transform:translateY(-5px)}}50%{{transform:translateY(5px)}}}}
.eq{{transform-box:fill-box;transform-origin:50% 100%;animation:eq 1s ease-in-out infinite alternate;}}
@keyframes eq{{0%{{transform:scaleY(.18)}}100%{{transform:scaleY(1)}}}}
.o{{animation:fade .2s ease-out both;}}
@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
.type{{animation-name:reveal;animation-fill-mode:both;}}
@keyframes reveal{{from{{clip-path:inset(0 100% 0 0)}}to{{clip-path:inset(0 0 0 0)}}}}
.cursor{{animation:fade .01s both, blink 1.1s steps(1) infinite;}}
@keyframes blink{{0%{{opacity:1}}50%{{opacity:0}}}}
@media (prefers-reduced-motion: reduce){{*{{animation:none!important}}.f{{visibility:hidden}}.bob .f:first-child{{visibility:visible}}}}
"""
    defs = (
        f'<linearGradient id="eqfill" x1="0" y1="1" x2="0" y2="0">'
        f'<stop offset="0" stop-color="{DUNE}"/><stop offset="0.6" stop-color="{SAND}"/>'
        f'<stop offset="1" stop-color="{NEON}"/></linearGradient>'
        f'<radialGradient id="glow"><stop offset="0" stop-color="{NEON}" stop-opacity="0.09"/>'
        f'<stop offset="1" stop-color="{NEON}" stop-opacity="0"/></radialGradient>'
    )
    glow = (f'<ellipse cx="{PANEL_X0 + panel_w / 2:.0f}" cy="{art_y0 + art_h / 2:.0f}" '
            f'rx="{panel_w * 0.62:.0f}" ry="{art_h * 0.7:.0f}" fill="url(#glow)"/>')
    divider = (f'<line x1="{CARD_X - 30}" y1="58" x2="{CARD_X - 30}" y2="{H - 24}" '
               f'stroke="{RULE}" stroke-dasharray="2 5"/>')
    body = glow + divider + art + "".join(bars) + "".join(card)
    return window(W, H, f"{USER}@{HOST}: ~", body, css=css, defs=defs,
                  label="Heramb Joshi: 3D ASCII thug-life glasses next to a neofetch-style profile card")


if __name__ == "__main__":
    out = ROOT / "assets" / "hero.svg"
    out.write_text(build(), encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size // 1024} KB)")
